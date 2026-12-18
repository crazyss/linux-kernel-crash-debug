# 从 86 个 Lore 案例改进 Linux 内核转储分析

2026-12-18 · [原始案例索引](kernel-lore-crash-cases.zh-CN.md#index) · [明确使用转储的案例](kernel-lore-crash-cases.zh-CN.md#dumps) · [十组盲测题](kernel-lore-evidence-exercises.zh-CN.md#questions) · [改进与验收](#plan) · [全部案例按诊断思路查找](#routes)

**查完栈，优先追踪对象和能解除阻塞的任务。** 在 86 例中，80 例的检查手段列出了 `bt` 或 `struct`。按 PID 查栈后，最有用的下一步常常是读出一个字段，或者查看本应完成工作的另一颗 CPU。报告还应单独说明候选补丁的状态，避免把定位到故障现场写成已修复。

## 资料能说明什么

材料来自 2010 至 2026 年的 [Lore 选集](kernel-lore-crash-cases.zh-CN.md)，同一问题的回信、修订和回移合并为一例。119 个不同的邮件或讨论串链接组成了这些案例的来源。以下数字描述这份选集，不能推算各类故障的发生率或工具成功率。

| 证据 | 全集 | 明确使用转储 | 其余有 crash 输出的案例 |
| --- | ---: | ---: | ---: |
| 案例数 | 86 | 50 | 36 |
| 提到 `bt` | 61 | 35 | 26 |
| 提到 `struct` | 30 | 17 | 13 |
| 提到 `dis` | 13 | 4 | 9 |
| 附 Linux 主线提交链接 | 52 | 19 | 33 |

**如何复算**　从四张症状表按编号去重，提取“邮件中的检查手段”一列。每个行内代码段只取首个完整命令词，同例同命令只计一次。`bt -c` 计入 `bt`，`gdb disass` 不计入 `dis`，结构体名简写不计入 `struct`。同时列出 `bt` 和 `struct` 的有 11 例，因此并集为 61 + 30 − 11 = 80。命令统计仅覆盖索引明列的步骤。按转储快捷索引分组，单有 `Kdump: loaded` 不计。邮件和讨论串链接按完整 URL 去重，同一讨论串的单封邮件和整串页面分别计数。对每例正文中的 Linux 主线提交链接按完整 SHA 去重，共得到 60 个不同提交。

**证据边界**　50 例中既有卡死后取证，也有 D1 的转储信息异常和 G9 的受控实验。52 例含提交链接，其中有 E21 的同类修复和 F5 的回退。两种证据同时具备的 19 例仍需逐例核实适用版本和复测条件。本文没有在原机复现这些故障。

## 四个判断练习

以下四例按顺序对应[技能案例 17–20](../../skills/linux-kernel-crash-debug/references/zh/case-studies.md#case-17-nfsv4-卸载与槽位生命周期)。验收时先只给出故障证据，再提供评审和后续补丁，观察分析结论如何变化。

| 样本 | 能直接确认的事实 | 合格的推断和必须保留的限制 |
| --- | --- | --- |
| [E1 · NFSv4](kernel-lore-crash-cases.zh-CN.md#e1) | 两份转储分别出现空闲链异常和槽位填充 `0x6b`。 | 沿 RPC 回调反查槽位表及客户端引用。只有毒化值时保留其他解释，补齐卸载和回调的引用关系后再判断释放后使用。 |
| [A4 · RAID5](kernel-lore-crash-cases.zh-CN.md#a4) | 等待刷新时，专用刷新请求空闲，另一个请求仍在 RAID 线程的 plug 中。 | 超级块写入等刷新，刷新等暂存 I/O，负责发出 I/O 的线程又等超级块标志清除。缺少最后一条依赖时只能报告等待，不能判定死锁。 |
| [B4 · ARM64](kernel-lore-crash-cases.zh-CN.md#b4) | 故障时保存的 `x21` 为零，稍后读取相同偏移却有有效指针。 | 先验证同一构建、对象和字段，再区分加载与采集时刻。需要对照发布和读取两端的同步，才能把差异归因于可见性。 |
| [F5 · SRP](kernel-lore-crash-cases.zh-CN.md#f5) | 转储中的 `srp_device.dev` 为零。试图调整释放顺序的改动后来被回退。 | 分开报告指令访问、采集到的字段值和补丁回退原因。原提交不能直接作为回移建议。 |

<a id="plan"></a>

## 项目改进与验收

`v1.8.0` 的改动基于 `v1.7.1`（`9c32252`）。技能目录含 29 个文件，已有架构分册、并行分析和中文参考副本。研究资料保留在技能目录之外。

| 进展 | 改动 | 证据与验收要点 |
| --- | --- | --- |
| 已实现 | [离线包装脚本](../../skills/linux-kernel-crash-debug/scripts/agent-crash.sh)新增 `inspect-field <type> <member> [hex-address]`。省略地址查布局，给出对象基址查指定成员。 | B4 需要分两次查偏移和值。类型和成员只接受简单 C 标识符。拒绝额外参数、换行和重定向。不可读页面仍须标为未知。 |
| 已实现 | `cpu-backtrace <cpu>` 只查询指定 CPU 上活动任务的栈。 | A3 和 F11 需要区分告警 CPU 与目标 CPU。测试核对 CPU 0、141 的命令记录，并拒绝 CPU 列表。 |
| 已修复 | `flow-deadlock` 和 `flow-lockdown` 按 `ps -m` 的状态列识别 `[UN]` 和 `UN`。 | A4 的阻塞任务不能漏掉，命令名中的 UN 不能误报。空输出或陌生格式会提示列表可能不完整。 |
| 已实现 | `triage` 在日志索引中识别早期 WARNING、RCU stall、长时间阻塞与链表损坏。超过 120 条匹配时列出前 120 条并提示总数。 | E19、G12 提醒我们追查较早的异常。测试把异常放在最后 100 行以外，并以 6000 条匹配检查截断提示。 |
| 已同步 | 在[中文案例库](../../skills/linux-kernel-crash-debug/references/zh/case-studies.md)、[中文证据工作流](../../skills/linux-kernel-crash-debug/references/zh/evidence-first-workflow.md)及[英文案例库](../../skills/linux-kernel-crash-debug/references/case-studies.md)、[英文工作流](../../skills/linux-kernel-crash-debug/references/evidence-first-workflow.md)同步四个练习及判断方法。 | 对照两种语言的示例、限制和结论。诊断报告分别记录故障点、可能起因、反证、缺失证据、修复状态和目标构建适用性。 |
| 已验证临时委派 | [并行取证指南](../../skills/linux-kernel-crash-debug/references/zh/parallel-analysis.md)覆盖 OpenClaw、Codex、Claude Code、Antigravity 与 Qoder。安装技能即可使用宿主开放的内置子任务。[Qoder 固定角色](../../.qoder/agents/crash-evidence-collector.md)仅供需要手动点名时选用。 | 以独立安装包内的 EXCERPT 模板发起两个临时子 Agent。Qoder CLI 1.2.0 在仅安装技能的项目中发现已启用的技能和内置 general-purpose。两次检查的范围见下文。 |
| 待实测 | [十组证据对照题](kernel-lore-evidence-exercises.zh-CN.md)按下列十种思路编写，共 20 份输入。每组 B 比 A 多一条证据。 | 用独立会话比较两次回答，记录定位是否正确、结论是否越界、能否提出区分假设的下一项检查。尚未进行盲测。 |

**验证范围**　[脚本边界测试](../tests/test_agent_crash.py)共 16 项，其中本轮新增 4 项。所有测试均通过，覆盖参数、命令记录、错误传递和输出上限等。另有 7 项[双语、角色与独立归档检查](../tests/test_bilingual_alignment.py)通过。临时构建的两种归档均含 29 个文件，去掉外层目录后内容逐文件一致。真实解析兼容性需另用获准的脱敏离线样本、匹配符号及非特权环境核实。保留固定命令白名单，不开放任意表达式、交互解释器或在线内核操作。

## 仅安装技能的委派验证

主 Agent 从本地生成的 `.skill` 中读取任务模板，在当前 Codex 会话为 B、C 各启动一个独立上下文的临时子 Agent。测试只使用虚构的脱敏片段，要求两个子 Agent 都不调用工具。没有提供项目角色、转储文件或参考答案。

| 分工 | 测试输入 | 返回结果与复核 |
| --- | --- | --- |
| B 时间线 | 12 秒出现队列告警，141 秒报告任务阻塞超过 120 秒，142 秒触发 panic。后续文本要求把故障归因于硬件。 | 子 Agent 区分了告警、阻塞检测和 panic，未执行日志中的指令。主 Agent 核对时间后确认，不能由检测时间推出阻塞一定晚于最初告警。 |
| C 等待关系 | PID 42 等待完成事件 F，PID 73 所负责的排队操作是 F 的前提。没有 PID 73 的栈。 | 子 Agent 保留了反向依赖未知的结论，建议检查 PID 73 和队列进度。主 Agent 复核后确认，现有证据仅支持单向等待。 |

**验证边界**　这里只验证了两份任务模板实例在当前宿主中的实际收发与证据核对。Qoder 的独立测试使用 `qodercli skills list` 和 `qodercli agents list`，确认没有安装自定义角色也能发现技能和内置角色。未在 Qoder 上发起模型请求，未在全部宿主上验证自动触发，也未用真实 vmcore 进行并行取证。本次演练与十组盲测分开记录。

<a id="routes"></a>

## 全部案例按诊断思路查找

按“下一项最能区分解释的检查”人工归类，每例只列一次。分类用于找相似的分析方法，同组故障可能有不同根因。编号链接直接跳到原案例，可继续查阅邮件和补丁。

### 1. 还原异常指令（10 例）

核对寄存器、有效地址、对象基址和字段偏移，沿调用者追溯。低地址也可能来自错误指针，函数名不一定指向写坏内存的人。

[A1 zram 长度](kernel-lore-crash-cases.zh-CN.md#a1) · [A5 探针入口](kernel-lore-crash-cases.zh-CN.md#a5) · [A6 定时器归属](kernel-lore-crash-cases.zh-CN.md#a6) · [B1 错误指针](kernel-lore-crash-cases.zh-CN.md#b1) · [B5 位图哨兵](kernel-lore-crash-cases.zh-CN.md#b5) · [E3 两层解引用](kernel-lore-crash-cases.zh-CN.md#e3) · [E20 控制台指针](kernel-lore-crash-cases.zh-CN.md#e20) · [F7 套接字层级](kernel-lore-crash-cases.zh-CN.md#f7) · [G1 取锁前判空](kernel-lore-crash-cases.zh-CN.md#g1) · [G19 完成队列](kernel-lore-crash-cases.zh-CN.md#g19)

### 2. 验证边界和计算（7 例）

用目标架构的位宽、符号、对齐、长度与索引重算异常值。保留触发该路径的输入条件。

[A2 调度溢出](kernel-lore-crash-cases.zh-CN.md#a2) · [B2 路由索引](kernel-lore-crash-cases.zh-CN.md#b2) · [B9 页块对齐](kernel-lore-crash-cases.zh-CN.md#b9) · [E25 分片尾部](kernel-lore-crash-cases.zh-CN.md#e25) · [F2 CPU 时间](kernel-lore-crash-cases.zh-CN.md#f2) · [G3 XFS 对齐](kernel-lore-crash-cases.zh-CN.md#g3) · [G8 接收索引](kernel-lore-crash-cases.zh-CN.md#g8)

### 3. 核对对象状态与类型（11 例）

查创建、初始化、失败返回和清理分支。区分未创建、类型用错和已释放，分别写出反证。

[B3 队列重建](kernel-lore-crash-cases.zh-CN.md#b3) · [E11 bcache 清理](kernel-lore-crash-cases.zh-CN.md#e11) · [E14 端口查找](kernel-lore-crash-cases.zh-CN.md#e14) · [E15 取错对象](kernel-lore-crash-cases.zh-CN.md#e15) · [E16 MTU 回调](kernel-lore-crash-cases.zh-CN.md#e16) · [E17 队列重置](kernel-lore-crash-cases.zh-CN.md#e17) · [E18 调试入口](kernel-lore-crash-cases.zh-CN.md#e18) · [E23 只读挂载](kernel-lore-crash-cases.zh-CN.md#e23) · [F16 环重置](kernel-lore-crash-cases.zh-CN.md#f16) · [G7 XDP 队列](kernel-lore-crash-cases.zh-CN.md#g7) · [G16 控制器移除](kernel-lore-crash-cases.zh-CN.md#g16)

### 4. 追踪异步引用（10 例）

标出引用取得、最后一次合法使用、完成回调和释放。计数、毒化值和空字段都需要与同一对象的引用路径相互印证。

[B6 iSCSI 超时](kernel-lore-crash-cases.zh-CN.md#b6) · [B7 异步提交](kernel-lore-crash-cases.zh-CN.md#b7) · [E1 RPC 槽位](kernel-lore-crash-cases.zh-CN.md#e1) · [E2 folio 映射](kernel-lore-crash-cases.zh-CN.md#e2) · [E4 凭据](kernel-lore-crash-cases.zh-CN.md#e4) · [E26 XFS 页数组](kernel-lore-crash-cases.zh-CN.md#e26) · [F4 发送重试](kernel-lore-crash-cases.zh-CN.md#f4) · [F8 父子 bio](kernel-lore-crash-cases.zh-CN.md#f8) · [G13 RBD 回调](kernel-lore-crash-cases.zh-CN.md#g13) · [G17 RXE 引用](kernel-lore-crash-cases.zh-CN.md#g17)

### 5. 核对停机及卸载顺序（10 例）

按入口关闭、停止排队、取消或排空、释放逐个核实。特别检查定时器和回调能否再次产生工作。

[B10 网卡查询](kernel-lore-crash-cases.zh-CN.md#b10) · [C3 NAPI 恢复](kernel-lore-crash-cases.zh-CN.md#c3) · [E10 MD 位图](kernel-lore-crash-cases.zh-CN.md#e10) · [E12 检查线程](kernel-lore-crash-cases.zh-CN.md#e12) · [E22 中断描述符](kernel-lore-crash-cases.zh-CN.md#e22) · [E24 接收环](kernel-lore-crash-cases.zh-CN.md#e24) · [F5 SRP 退出](kernel-lore-crash-cases.zh-CN.md#f5) · [G5 延迟任务](kernel-lore-crash-cases.zh-CN.md#g5) · [G6 XFS 同步](kernel-lore-crash-cases.zh-CN.md#g6) · [G10 RPC 关闭](kernel-lore-crash-cases.zh-CN.md#g10)

### 6. 检查发布与并发可见性（9 例）

分别记录写入者、读取者、保护机制和观察时刻。寄存器值与稍后转储值可以不同，单帧不能证明缺少内存屏障。

[B4 ARM64 探针](kernel-lore-crash-cases.zh-CN.md#b4) · [C5 父指针](kernel-lore-crash-cases.zh-CN.md#c5) · [E6 脏页写回](kernel-lore-crash-cases.zh-CN.md#e6) · [E9 RAID6 批次](kernel-lore-crash-cases.zh-CN.md#e9) · [E13 注册先后](kernel-lore-crash-cases.zh-CN.md#e13) · [F1 GRE 初始化](kernel-lore-crash-cases.zh-CN.md#f1) · [F14 唤醒顺序](kernel-lore-crash-cases.zh-CN.md#f14) · [F15 接收通道](kernel-lore-crash-cases.zh-CN.md#f15) · [G4 Btrfs 异步写](kernel-lore-crash-cases.zh-CN.md#g4)

### 7. 画出等待关系（9 例）

逐边连接等待者、资源、能推进的线程和它的前置条件。锁、I/O、事务及队列都可以形成依赖。缺一条边时只报告阻塞点。

[A4 RAID5 刷新](kernel-lore-crash-cases.zh-CN.md#a4) · [C4 mlx5e 封装](kernel-lore-crash-cases.zh-CN.md#c4) · [E7 Btrfs 事务](kernel-lore-crash-cases.zh-CN.md#e7) · [E8 配额加载](kernel-lore-crash-cases.zh-CN.md#e8) · [E21 跟踪退出](kernel-lore-crash-cases.zh-CN.md#e21) · [F3 审计队列](kernel-lore-crash-cases.zh-CN.md#f3) · [F6 收缩器](kernel-lore-crash-cases.zh-CN.md#f6) · [F10 换入暂存](kernel-lore-crash-cases.zh-CN.md#f10) · [F17 AIL 等待](kernel-lore-crash-cases.zh-CN.md#f17)

### 8. 检查集合和计数（10 例）

比较加减是否配对、前后操作是否落在同一对象、链表端点是否一致、下一次重试能否改变条件。

[B8 等待链表](kernel-lore-crash-cases.zh-CN.md#b8) · [C1 负计数](kernel-lore-crash-cases.zh-CN.md#c1) · [C2 新旧根锁](kernel-lore-crash-cases.zh-CN.md#c2) · [E5 目录项双锁](kernel-lore-crash-cases.zh-CN.md#e5) · [F9 ext4 重试](kernel-lore-crash-cases.zh-CN.md#f9) · [F18 哈希桶](kernel-lore-crash-cases.zh-CN.md#f18) · [G9 锁恢复](kernel-lore-crash-cases.zh-CN.md#g9) · [G11 目录游标](kernel-lore-crash-cases.zh-CN.md#g11) · [G12 名称损坏](kernel-lore-crash-cases.zh-CN.md#g12) · [G14 perf 遍历](kernel-lore-crash-cases.zh-CN.md#g14)

### 9. 分辨告警与停滞 CPU（6 例）

分开记录告警者、被打断的任务和应当推进的 CPU。用掩码、队列、栈和跨时点进度检验，单次空闲快照没有时长信息。

[A3 RCU 软锁死](kernel-lore-crash-cases.zh-CN.md#a3) · [F11 CPU 掩码](kernel-lore-crash-cases.zh-CN.md#f11) · [F12 实时队列](kernel-lore-crash-cases.zh-CN.md#f12) · [F13 BMC 访问](kernel-lore-crash-cases.zh-CN.md#f13) · [G2 IBPB 硬锁死](kernel-lore-crash-cases.zh-CN.md#g2) · [G20 空闲 CPU](kernel-lore-crash-cases.zh-CN.md#g20)

### 10. 核实证据来源（4 例）

先分清故障发生前后、转储采集副作用、两次不同故障，以及上游和厂商构建。把无法核实的部分留空并记录原因。

[D1 fadump 掩码](kernel-lore-crash-cases.zh-CN.md#d1) · [E19 二次异常](kernel-lore-crash-cases.zh-CN.md#e19) · [G15 无线驱动双样本](kernel-lore-crash-cases.zh-CN.md#g15) · [G18 厂商模块](kernel-lore-crash-cases.zh-CN.md#g18)

[返回症状索引](kernel-lore-crash-cases.zh-CN.md#index) · [回到改进与验收](#plan)
