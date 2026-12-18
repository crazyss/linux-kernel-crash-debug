# Linux Kernel Crash Debug Skill

[English](README.md) | 中文

**Linux Kernel Crash Debug Skill** 提供基于 crash 工具的 Linux 内核崩溃分析流程、参考资料和供 agent 使用的离线分析封套，强调证据优先。

> [!TIP]
> **v1.8.1 亮点 · 只装一个 Skill，多个子 Agent 并行排查宕机**
>
> 在支持并允许委派的会话中，主 Agent 可以让子 Agent 分头核对故障指令、日志时间线、任务等待关系和内存对象，再交叉验证结论。无需另装角色。无法委派时，主 Agent 会顺序完成检查。
>
> v1.8.1 在分工前会检查宿主是否自动共享对话历史或附件。在线跟踪与 kdump 配置仅限运维人员执行。
>
> [查看示例和五个平台的使用说明](#安装一次按需并行分析) · [提交 Issue](https://github.com/crazyss/linux-kernel-crash-debug/issues/new/choose) · [提交修复 PR](https://github.com/crazyss/linux-kernel-crash-debug/compare)

本技能最初面向 OpenClaw 发布，通过 [ClawHub](https://clawhub.ai/crazyss/skills/linux-kernel-crash-debug) 分发。ClawHub 仍是主要发布渠道，GitHub Releases 和 `npx skills` 提供其他安装入口。

如果这个技能对你有帮助，欢迎在 [GitHub 点个 Star](https://github.com/crazyss/linux-kernel-crash-debug)。

## 功能特性

- **快速入门指南**：核心命令和调试流程
- **证据优先分诊**：产物校验、故障时间线、竞争假设与置信度报告
- **完整命令参考**：所有 crash utility 命令及示例
- **高级技巧**：内存分析、链表遍历、地址翻译
- **生产环境检测**：pstore/ramoops、watchdog、KFENCE、KCSAN 与 drgn 自动化
- **定点取证打法**：KMSAN 来源链、DMA 映射核对、按任务故障注入、条件轨迹捕获与 RCU stall 差分（[操作方案](skills/linux-kernel-crash-debug/references/debug-tools-guide.md#8-targeted-playbooks-close-a-specific-evidence-gap)、[RCU 判读](skills/linux-kernel-crash-debug/references/evidence-first-workflow.md#521-rcu-stalls-compare-the-same-grace-period)）
- **架构说明**：x86_64 与 ARM64 各有独立指南（故障解码、寄存器、栈、参数恢复），仅在转储的 `MACHINE` 匹配时加载
- **实战案例**：kernel BUG、死锁、OOM、NULL 指针、栈溢出
- **vmcore 知识**：ELF 格式、VMCOREINFO、转储文件类型

## 安装

### OpenClaw（通过 ClawHub）

```bash
clawhub install linux-kernel-crash-debug
```

### `npx skills`（Codex、Claude Code 等）

在要使用技能的项目目录执行以下命令。出现提示时，选择你使用的 Agent。 [查看 skills.sh 页面](https://www.skills.sh/crazyss/linux-kernel-crash-debug/linux-kernel-crash-debug)

```bash
npx skills@1.9.0 add crazyss/linux-kernel-crash-debug --skill linux-kernel-crash-debug
```

也可以追加 `-a codex`、`-a claude-code`、`-a antigravity-cli`、`-a cursor` 或 `-a gemini-cli` 来指定 Agent。安装到多个 Agent 时可重复使用 `-a`，加 `-g` 可安装到用户级目录。上述安装器需要 Node.js 22.20.0 或更新版本。实际分析在 Linux 环境执行，需要 `crash`、Bash、GNU coreutils，以及可读取的离线转储和与之匹配的 `vmlinux`。 [Skills CLI 文档](https://github.com/vercel-labs/skills/blob/main/docs/commands.md)

### 手动安装

OpenClaw 用户可从项目发布页下载 `linux-kernel-crash-debug.skill`。在下载目录中执行以下命令，把 `v1.8.1` 换成所选的发布标签。命令用 `gh` 查询 GitHub 为该发布资产记录的 SHA-256，再用 `sha256sum` 校验本地文件。 [GitHub Releases](https://github.com/crazyss/linux-kernel-crash-debug/releases)

```bash
(
  set -euo pipefail
  tag=v1.8.1
  asset=linux-kernel-crash-debug.skill
  digest=$(gh api "repos/crazyss/linux-kernel-crash-debug/releases/tags/$tag" \
    --jq '.assets[] | select(.name == "linux-kernel-crash-debug.skill") | .digest // empty')
  if [[ ! $digest =~ ^sha256:[0-9a-f]{64}$ ]]; then
    printf 'No SHA-256 digest found for %s in %s\n' "$asset" "$tag" >&2
    exit 1
  fi
  printf '%s  %s\n' "${digest#sha256:}" "$asset" | sha256sum --check --strict
)
```

看到 `linux-kernel-crash-debug.skill: OK` 后，再解压到新的 `linux-kernel-crash-debug` 目录。其他 Agent 可从已审阅的 Git 版本复制完整的通用技能目录。将该目录放入下表对应位置，目录内的 `SKILL.md` 应与 `scripts/` 和 `references/` 同级。 [通用技能目录](skills/linux-kernel-crash-debug/)

| Agent | 项目级技能目录 | 用户级技能目录 |
| --- | --- | --- |
| Codex、Cursor、Gemini CLI | `.agents/skills/` | `~/.agents/skills/` |
| Claude Code | `.claude/skills/` | `~/.claude/skills/` |
| Google Antigravity CLI（`agy`） | `.agents/skills/` | `~/.gemini/config/skills/` |
| Qoder CLI / IDE | `.qoder/skills/` | `~/.qoder/skills/` |
| OpenClaw | `<workspace>/skills/` | `~/.openclaw/skills/` |

### 安装一次，按需并行分析

只需将上面的完整技能目录安装到所用软件的技能路径。启动支持委派的会话后，可以直接提出以下请求。

> 使用 linux-kernel-crash-debug 分析这份转储。请启动子 Agent 并行核对故障指令、时间线和任务等待关系，最后由主 Agent 复核结论。若无法委派，说明原因并继续。

[并行取证指南](skills/linux-kernel-crash-debug/references/zh/parallel-analysis.md)包含 OpenClaw、Codex、Claude Code、Antigravity 和 Qoder 的调用方式。主 Agent 按需生成临时任务。默认只传脱敏片段，子 Agent 无需访问原始转储。宿主不支持或不允许委派时，主 Agent 顺序完成。安装技能不会开启平台权限，也不会向项目或用户目录写入角色定义。

如需在 Qoder 中手动点名固定角色，可选用[项目角色模板](.qoder/agents/crash-evidence-collector.md)。常规并行分析无需这一步。

## 快速开始

以下为人工交互参考；Agent 使用 `scripts/agent-crash.sh` 分析离线普通文件，
并遵循 [SKILL_CN.md](skills/linux-kernel-crash-debug/SKILL_CN.md) 的安全契约。

```bash
# 启动 crash 会话
crash vmlinux vmcore

# 基本调试流程
crash> sys              # 查看 panic 原因
crash> log              # 查看内核日志
crash> bt               # 调用栈回溯
crash> struct <type>    # 检查数据结构
crash> kmem <addr>      # 内存分析
```

## 技能源文件

[技能目录](skills/linux-kernel-crash-debug/)包含 `SKILL.md`、`SKILL_CN.md`、`scripts/` 和 `references/`。`SKILL.md` 是精简入口，按需路由到 `references/`，架构说明在 `references/arch/`。Agent 加载的是英文文件，`SKILL_CN.md` 与 `references/zh/` 是中文阅读副本，由 CI 测试保持对齐。两个发布包均从这里生成，包内的技能入口带有 OpenClaw 所需的 Linux 和 `crash` 依赖声明。

## 使用方法

此技能适用于以下 Linux 内核调试任务：
- kernel crash / kernel panic
- vmcore 分析
- crash utility
- kernel oops 调试
- 内核崩溃调试

## 从内核邮件学习排障

[86 个 Lore 案例](.github/research/kernel-lore-crash-cases.zh-CN.md)可按症状、函数和命令检索，其中 50 例明确使用了转储。[案例总结与项目改进](.github/research/kernel-lore-project-review.zh-CN.md)按诊断思路归类，说明证据能支持哪些结论。两份资料都只保留在仓库中。随技能安装的[案例 17–20](skills/linux-kernel-crash-debug/references/zh/case-studies.md#case-17-nfsv4-卸载与槽位生命周期)分别讨论 NFSv4、RAID5、ARM64 和 SRP。

## 参与贡献

如果子 Agent 没有启动、分析遗漏了关键证据，或你遇到其他问题，欢迎反馈。

- **报告问题**　[新建 Issue](https://github.com/crazyss/linux-kernel-crash-debug/issues/new/choose)，附上所用软件及版本、Skill 版本、复现步骤、预期和实际结果。
- **提交改进**　欢迎[发起 Pull Request](https://github.com/crazyss/linux-kernel-crash-debug/compare)，改进提示词、平台适配、脚本或文档。详见[贡献指南](CONTRIBUTING.md)。
- **分享修复补丁**　也可以在[相关 Issue](https://github.com/crazyss/linux-kernel-crash-debug/issues) 中贴出脱敏后的最小 diff 或公开补丁链接，说明适用版本和验证结果。

公开反馈前请移除主机名、私有路径和凭据。请勿上传原始 `vmcore` 或未经脱敏的日志。

## 资源链接

- [Crash Utility 白皮书](https://crash-utility.github.io/crash_whitepaper.html)
- [Crash Utility 文档](https://crash-utility.github.io/)
- [Crash 帮助页面](https://crash-utility.github.io/help_pages/)

## 致谢

`.agents/rules` 目录包含的代码规范与系统提示词源自 [awesome-claude-code-toolkit](https://github.com/rohitg00/awesome-claude-code-toolkit) 项目。

## 许可证

本项目采用 MIT 许可证 - 详见 [LICENSE](LICENSE) 文件。

---

Made with passion for Linux kernel debugging
