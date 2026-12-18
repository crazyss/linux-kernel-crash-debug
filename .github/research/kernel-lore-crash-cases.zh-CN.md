# Linux 宕机后如何用 crash 定位问题

从 [Linux 内核邮件归档 Lore](https://lore.kernel.org/all/) 整理 **86 个案例**，覆盖 2010 至 2026 年。每例都能在原信或讨论串中找到 `crash>` 命令和输出。按故障合并同一问题的回信、补丁修订与稳定版回移。整理于 2026-12-18。

**从这里开始**　[诊断思路与项目改进](kernel-lore-project-review.zh-CN.md) · [明确有转储的 50 例](#dumps) · [全部症状索引](#index) · [对照主线提交](#table-e) · [复测与争议](#table-f) · [转储分析讨论](#table-g) · [命令速查](#lookup)

| 排查问题 | 推荐先读 | 最值得核对的证据 |
| --- | --- | --- |
| 栈顶是通用函数，真正出错的是谁？ | [A1 · zram](#a1) · [A6 · qla2xxx](#a6) | 用调用者寄存器还原长度，或用结构体偏移反查定时器所属对象。 |
| 怀疑释放后使用，如何验证？ | [E1 · NFSv4](#e1) · [G13 · RBD](#g13) | 核对对象填充值、链表毒化值和异步回调的生命周期。 |
| 整机卡住，如何从一堆栈找到等待环？ | [A4 · RAID5](#a4) · [E8 · ReiserFS](#e8) · [E21 · strace](#e21) | 找等待方、锁持有者和本应发出完成信号的任务。 |
| 寄存器和内存不一致，应该相信谁？ | [B4 · ARM64](#b4) · [G4 · Btrfs](#g4) | 区分指令执行时的值、其他 CPU 可见的值和采集时的值。 |
| 如何判断补丁是否真解决了问题？ | [E9 · RAID6](#e9) · [F4 · NVMe/TCP](#f4) · [F5 · SRP](#f5) | 核对复测时长、故障分支有没有执行，以及补丁后来是否回退。 |

日期按 UTC 计，署名为所链邮件的发信人、讨论串首发者或主要分析者。标题有节略。结论按所链材料标注，补丁提议、短期未复现、进入主线和发行版回移是不同阶段。

> 本文摘述公开邮件，未在这些机器上复现。命令只保留用于识别分析步骤的片段，省略了部分参数。复查自己的转储时，请在隔离、非特权环境中使用与故障内核匹配的调试符号和离线文件。PID、地址、结构体偏移和状态位按实际构建核对。不要将原始转储或未经脱敏的输出上传到公共服务。

<a id="dumps"></a>

## 明确有转储的 50 例

原文明确提到实际分析的 `vmcore`、crash dump、kdump 转储或展示了 `DUMPFILE`。仅出现 `Kdump: loaded` 不计入。这里包括卡死后取证、[转储信息异常](#d1)及[受控实验](#g9)。另外 36 例也有工具输出，但未据此推定采集方式。

**想看处理结果，可先读这六例。** [A1](#a1)、[E9](#e9)、[E23](#e23)、[E24](#e24)、[E26](#e26) 都有代码改动和复测反馈。[G1](#g1) 还有维护者追问正式补丁的回信，能看出现场验证和补丁合入之间的区别。

- **内存、调度与停滞**　[A1 zram 换出](#a1) · [A2 EEVDF 溢出](#a2) · [A3 RCU 停滞](#a3) · [F2 CPU 时间计算](#f2) · [F10 换入阻塞](#f10) · [F11 实时内核软锁死](#f11) · [F12 实时队列为空](#f12) · [G2 IBPB 硬锁死](#g2) · [G14 perf 事件遍历](#g14) · [G20 空闲 CPU](#g20)
- **块设备与存储驱动**　[A4 RAID5 卡死](#a4) · [A6 qla2xxx 定时器](#a6) · [E9 RAID6 条带](#e9) · [E14 qla2xxx 端口](#e14) · [F4 NVMe/TCP 发送](#f4) · [F7 NVMe/TCP 重连](#f7) · [F8 NVMe 多路径](#f8) · [G5 dm-thin 延迟任务](#g5) · [G13 RBD 回调](#g13) · [G16 mpt3sas 卸载](#g16) · [G19 lpfc 完成队列](#g19)
- **文件系统与目录项**　[E5 OCFS2 双锁](#e5) · [E23 OverlayFS 层选择](#e23) · [E26 XFS 页数组](#e26) · [F9 ext4 回写](#f9) · [G1 kernfs 移除](#g1) · [G3 XFS 日志对齐](#g3) · [G4 Btrfs 压缩写](#g4) · [G6 XFS 卸载](#g6) · [G11 tmpfs 目录遍历](#g11) · [G12 dentry 损坏](#g12)
- **NFS 与远程调用**　[E1 NFSv4 槽位](#e1) · [F6 同机 NFS 死锁](#f6) · [G9 NFSv4 锁误报](#g9) · [G10 NFS 回调关闭](#g10)
- **网络与 RDMA**　[E24 AF_PACKET 定时器](#e24) · [E25 网状网络分片](#e25) · [F1 GRE 链路切换](#f1) · [F18 TCP 查找](#f18) · [G7 i40e 加载 XDP](#g7) · [G8 NetXen 缓冲区](#g8) · [G15 无线驱动](#g15) · [G17 RXE 释放对象](#g17) · [G18 RDMA 断连](#g18)
- **其他内核路径与转储质量**　[A5 探针寄存器](#a5) · [D1 fadump 在线掩码](#d1) · [E19 DRM 二次异常](#e19) · [E20 控制台指针](#e20) · [E22 IRQ 描述符](#e22) · [F3 auditd 积压](#f3)

<a id="index"></a>

## 按症状查找

[基础案例 A–D](#table-ad) · [主线对照 E](#table-e) · [复测与争议 F](#table-f) · [转储讨论 G](#table-g)

<a id="table-ad"></a>

**A–D　故障分析与转储可靠性（22）**　A 组注明转储，B 组为崩溃与异常，C 组为卡死与死锁，D 组讨论转储信息。

| 编号 | 现象 | 搜索栈或日志时可用的关键词 | 邮件中的检查手段 |
| --- | --- | --- | --- |
| [A1](#a1) | zram 换出时 kswapd0 崩溃 | `memcpy_power7`、`zs_obj_write` | `bt`、NIP / LR |
| [A2](#a2) | EEVDF 有可运行任务却选不到下一个任务 | `pick_next_task_fair`、`avg_vruntime` | `bt`、`p runqueues`、`struct` |
| [A3](#a3) | RCU 软锁死，告警 CPU 和停滞 CPU 不同 | `rcu_sched`、`force_qs_rnp` | `bt`、`bt -c 141` |
| [A4](#a4) | RAID5 整机卡住，超级块写入等不到完成 | `md0_reclaim`、`MD_SB_CHANGE_PENDING` | `ps -m`、`bt`、`blk_flush_queue` |
| [A5](#a5) | 探针处理函数拿到空寄存器指针 | `kprobe_ftrace_handler`、`regs` | `dis … -r` |
| [A6](#a6) | 定时器链表损坏，回查到 qla2xxx | `get_next_timer_interrupt`、`abort` | `rd`、`struct -ox` |
| [B1](#b1) | RDMA 创建队列时在低地址触发页故障 | `ib_create_qp`、`0x98` | `log`、`bt` |
| [B2](#b2) | KVM 宿主机更新虚拟中断路由时 panic | `svm_update_pi_irte` | `bt`、异常 RIP |
| [B3](#b3) | ice 网卡重建失败后仍访问队列映射 | `ice_ena_vf_q_mappings` | `bt`、`struct ice_vsi` |
| [B4](#b4) | ARM64 寄存器为零，转储里的同一字段却非空 | `kprobe_perf_func`、`perf_events` | `struct … -o`、`struct` |
| [B5](#b5) | ACPI 节能线程清 CPU 位图时访问非法地址 | `exit_round_robin`、`lock btr` | `dis -lr`、`px`、`sym` |
| [B6](#b6) | iSCSI 超时路径判空后仍崩溃 | `iscsi_eh_cmd_timed_out` | `dis -l`、`struct scsi_cmnd` |
| [B7](#b7) | OCFS2 异步 I/O 提交后访问已释放对象 | `ocfs2_file_write_iter`、`-EIOCBQUEUED` | `struct -x kiocb` |
| [B8](#b8) | bcache 等待队列出现链表损坏 | `list_add corruption`、`btree_cache_wait` | `struct list_head` |
| [B9](#b9) | 页分配器 BUG 只在部分内存布局上出现 | `move_freepages`、`page_zone` | `log`、`bt -r`、`kmem -p` |
| [B10](#b10) | 读网卡速度或双工状态时 panic | `speed_show`、`duplex_show` | `bt`、`net_device.state` |
| [C1](#c1) | RAID10 校验时所有 I/O 堵住 | `raise_barrier`、`wait_barrier` | `struct r10conf` |
| [C2](#c2) | bcache 根节点锁长期无人释放 | `bch_sectors_dirty_init`、`c->root` | `struct rw_semaphore`、`list` |
| [C3](#c3) | PCI 故障恢复时多个进程进入不可中断睡眠 | `eehd`、`napi_disable` | `ps`、`bt 213`、`dis -ls` |
| [C4](#c4) | mlx5e 流规则下发与邻居更新相互等待 | `mlx5e_attach_encap`、`init_done` | 两份 `bt` |
| [C5](#c5) | s390 大量挂载 LUN 时卡在自旋锁 | `zfcp_dbf_rec_action_lvl` | `bt 17723`、`zfcp_unit` |
| [D1](#d1) | PowerPC 的 vmcore 显示只剩一颗 CPU 在线 | `fadump`、CPU 掩码不一致 | `p -x` |

<a id="table-e"></a>

**E　故障分析与主线提交对照（26）**　大部分案例可直接对照主线修复。E21 链接同类死锁，E26 是报告者回溯的已有修复。

| 编号 | 现象 | 检索关键词 | 邮件中的检查手段 | 进展 |
| --- | --- | --- | --- | --- |
| [E1](#e1) | NFSv4 卸载后，异步 RPC 访问已释放的槽位 | `nfs41_free_stateid_done` | `bt`、`kmem`、`nfs4_slot` | 主线修复 |
| [E2](#e2) | NFS 写回时从 folio 反查 inode 崩溃 | `nfs_inode_remove_request` | `kmem`、`file.f_mapping`、`folio.mapping` | 主线修复 |
| [E3](#e3) | NFSD 在卸载 rpc_pipefs 后访问地址 0x68 | `__cld_pipe_upcall` | `bt`、`dis -lr`、字段偏移 | 主线修复 |
| [E4](#e4) | NFS 本地写入触发凭据释放断言 | `__put_cred` | `bt -F`、`rd`、`task -R cred` | 主线修复 |
| [E5](#e5) | OCFS2 同一目录项出现两把锁 | `ocfs2_dentry_attach_lock` | `kmem`、`struct ocfs2_dentry_lock` | 主线修复 |
| [E6](#e6) | OCFS2 移动区间时复制到脏页 | `ocfs2_duplicate_clusters_by_page` | `bt` | 主线修复 |
| [E7](#e7) | Btrfs 分配系统块组时两个事务互等 | `chunk_bytes_reserved` | `bt -FF`、`task -R journal_info`、`struct` | 主线修复 |
| [E8](#e8) | ReiserFS 挂载时配额加载与工作线程互等 | `reiserfs_quota_on_mount` | `ps`、`bt`、`rd`、`struct rt_mutex` | 主线修复 |
| [E9](#e9) | RAID6 复用条带时批次指针仍未清空 | `init_stripe`、`batch_head` | `bt`、`l`、`ps` | 主线修复 |
| [E10](#e10) | MD 阵列拆除时位图写回调访问空指针 | `super_written` | `bt`、`struct mddev` | 主线修复 |
| [E11](#e11) | bcache 注册失败后在清理路径再次崩溃 | `cache_set_flush` | `bt`、`dis` | 主线修复 |
| [E12](#e12) | bcache 检查线程未结束，主线程先退出 | `bch_btree_node_read_done` | `bt`、`struct btree.parent` | 主线修复 |
| [E13](#e13) | qla2xxx 后台线程跑在 SCSI 主机注册之前 | `qla2x00_fdmi_register` | `dis`、`ps`、`bt`、`Scsi_Host.shost_data` | 主线修复 |
| [E14](#e14) | qla2xxx 端口搜索失败后仍安排会话删除 | `qlt_schedule_sess_for_deletion` | `bt`、异常帧 | 主线修复 |
| [E15](#e15) | irdma 卸载时工作线程卡进自旋锁 | `irdma_free_pending_cqp_request` | `bt 3669` | 主线修复 |
| [E16](#e16) | 隧道发送路径的 MTU 回调为空 | `ip_md_tunnel_xmit` | `struct sk_buff`、`dst_entry.ops`、`dst_ops.mtu` | 主线修复 |
| [E17](#e17) | HTB 与 fq_codel 组合在重置时崩溃 | `htb_qlen_notify` | `bt` | 主线修复 |
| [E18](#e18) | 读取 vmwgfx 调试文件时解引用空管理器 | `ttm_resource_manager_debug` | `bt` | 主线修复 |
| [E19](#e19) | 休眠过程中一次 DRM 警告变成二次异常 | `report_bug`、`BUGFLAG_DONE` | `bt`、源码行定位 | 主线修复 |
| [E20](#e20) | s390x 日志打印时控制台指针指向了代码段 | `console_unlock`、`record_print_text` | `print`、`sym`、`bt` | 主线修复 |
| [E21](#e21) | strace 跟踪多线程程序执行 exec 时卡死 | `mm_access`、`flush_old_exec` | `bt 5138`、`bt 5140`、`bt 5141` | 同类修复 |
| [E22](#e22) | x86 移除设备后中断描述符仍留在 CPU 向量表 | `smp_irq_move_cleanup_interrupt` | `bt`、`kmem`、`rd`、`tree` | 主线修复 |
| [E23](#e23) | 只读 OverlayFS 编码根目录句柄时走错层 | `ovl_encode_real_fh` | `bt` | 主线修复 |
| [E24](#e24) | AF_PACKET 接收环已释放，定时器仍访问旧页 | `prb_retire_rx_blk_timer_expired` | `struct pgv`、异常 RIP | 主线修复 |
| [E25](#e25) | 网状网络重组分片时 skb 尾部越界 | `skb_over_panic`、`batadv_frag_skb_buffer` | `log`、`bt` | 主线修复 |
| [E26](#e26) | XFS 缓冲区页数为 16，页数组却为空 | `xfs_buf_offset`、`b_pages` | `struct xfs_buf` | 回溯已有修复 |

<a id="table-f"></a>

**F　复测、回退与仍有争议的判断（18）**　优先看后续回复如何改变最初判断。标注的状态仅限所链材料。

| 编号 | 现象 | 检索关键词 | 邮件中的检查手段 | 进展 |
| --- | --- | --- | --- | --- |
| [F1](#f1) | GRE 链路抖动时在 ICMP 错误处理路径 panic | `ipgre_tunnel_xmit`、`icmp_send` | `bt`、`log` | 试验通过 |
| [F2](#f2) | 长时间运行后，CPU 时间统计出现除法异常 | `task_times`、`thread_group_times` | `bt`、转储概要 | 试验通过 |
| [F3](#f3) | auditd 自己等审计队列腾出空间 | `audit_log_start` | `bt 1426` | 试验通过 |
| [F4](#f4) | NVMe/TCP 发送失败，重试时请求已经空闲 | `nvme_tcp_try_send`、`mq_hctx` | `struct nvme_tcp_request`、`struct request` | 有限复测 |
| [F5](#f5) | SRP 回收命令时主机资源已失效 | `srp_exit_cmd_priv` | `struct srp_device`、`dis -s` | 补丁回退 |
| [F6](#f6) | 同机 NFS 客户端与服务端导致系统任务阻塞 | `shrinker_rwsem`、`nfs4_evict_inode` | `p`、`task_struct.pid`、`bt` | 待复测 |
| [F7](#f7) | NVMe/TCP 重连在地址 0x230 处崩溃 | `nvme_tcp_start_queue`、`sk_callback_lock` | `bt -l`、`struct sock -o` | 修正判断 |
| [F8](#f8) | NVMe 多路径切换时父子 bio 的生命周期不同 | `bio_endio`、`bio_chain_endio` | `bt`、`p` 检查两份 `bio` | 版本受限 |
| [F9](#f9) | ext4 回写线程连续多日占满一个 CPU | `ext4_mb_discard_group_preallocations` | `list`、`struct -xo`、`rd` | 定位到循环 |
| [F10](#f10) | ARM64 换入页面时请求留在任务的 plug 中 | `swapcache_prepare`、`blk_plug` | `ps -S`、`task`、`struct blk_plug` | 待验证 |
| [F11](#f11) | 实时内核软锁死，停止其他 CPU 的线程在等谁 | `stop_machine_yield`、`nbcon_reacquire` | `struct cpumask`、`eval -b`、`bt -c 27` | 定位到 CPU |
| [F12](#f12) | 实时调度选择任务时只找到优先级哨兵 | `pick_next_rt_entity`、`MAX_RT_PRIO` | `runq`、`struct rt_rq`、`bt` | 状态矛盾 |
| [F13](#f13) | IPMI 硬锁死时，哪次访问触发了 BMC 查询 | `ipmi_si`、`aux_firmware_rev_show` | `bt -l`、`files`、`log -c` | 定位到操作 |
| [F14](#f14) | bcache 唤醒等待者时指针可能已经失效 | `closure_sync_fn`、`wake_up_process` | `bt`、`dis` | 区分两种竞态 |
| [F15](#f15) | mlx5 子接口尚未打开完毕就开始收包 | `mlx5i_handle_rx_cqe`、`channel_stats` | `bt -s`、`bt -s 4970` | 方案演变 |
| [F16](#f16) | TCMU 重置环形缓冲区时向空基址写入 | `tcmu_reset_ring_store` | `bt`、`dis` | 区分两种时序 |
| [F17](#f17) | XFS 设备掉线后卸载一直等待 | `xfs_ail_push_all_sync` | `dmesg`、`bt 3368` | 定位到等待点 |
| [F18](#f18) | TCP 查找已建立连接时反复遍历错误的桶 | `__inet_lookup_established`、`sk_nulls_node` | `p` 检查哈希桶和套接字 | 版本受限 |

<a id="table-g"></a>

**G　从转储还原现场的讨论（20）**　本组各例均明确使用了转储。G1 至 G5 包含补丁或更新反馈，G9 是受控实验，其余案例可按证据和进展筛选。

| 编号 | 现象 | 检索关键词 | 邮件中的检查手段 | 进展 |
| --- | --- | --- | --- | --- |
| [G1](#g1) | 5.17 起卸载 resctrl 时出现低地址缺页 | `kernfs_remove`、`kn_info` | `sys`、`bt` | 报告者确认 |
| [G2](#g2) | 启用 IBPB 后，创建任务时硬锁死 | `wake_up_new_task`、`_raw_spin_lock` | `runq -m -c 57`、`bt 8173` | 厂商回复 |
| [G3](#g3) | 32 位 x86 上 XFS 格式化日志项触发断言 | `xfs_buf_item_format`、`xfs_log_vec` | `bt`、`gdb disass /m` | 补丁复测 |
| [G4](#g4) | ARM64 压缩写入时 Btrfs 工作线程 Oops | `btrfs_work_helper`、`async_chunk` | `struct async_chunk` | 数日复测 |
| [G5](#g5) | dm-thin 销毁工作队列后仍有延迟任务入队 | `__queue_work`、`delayed_work_timer_fn` | `struct workqueue_struct`、`rd`、`struct delayed_work` | 24 小时复测 |
| [G6](#g6) | XFS 卸载时，同一挂载点仍有后台同步 | `xlog_get_lowest_lsn`、`xfs_sync_worker` | `bt -f`、`dis`、`xfs_trans_t` | 补丁讨论 |
| [G7](#g7) | Intel X722 加载 XDP 程序立即 panic | `i40e_xdp`、`i40e_xdp_setup` | `bt` | 驱动方确认 |
| [G8](#g8) | NetXen 接收路径可能重复处理同一缓冲区 | `netxen_process_rcv_ring`、`ref_handle` | `bt` | 防御性补丁 |
| [G9](#g9) | NFSv4 服务端重启后误报锁恢复失败 | `Lock reclaim failed`、`NFS_LOCK_TRY_RECLAIM` | `log`、`px`、`list -H`、`inode.i_flctx` | 受控取证 |
| [G10](#g10) | Btrfs 与 NFS 高负载下 CPU 停滞，主机最终挂起 | `rpc_shutdown_client`、`nfsd4_process_cb_update` | `set`、`bt`、`rpc_task.tk_runstate` | 交叉核对 |
| [G11](#g11) | tmpfs 遍历目录 A，却读到了目录 B 的内容 | `dcache_readdir`、`next_positive` | `bt`、`struct dir_context` | 还原遍历位置 |
| [G12](#g12) | PowerPC 路径查找时目录项名称指针为零 | `dentry_string_cmp`、`__d_lookup_rcu` | `gdb l*`、`struct dentry` | 排除简单解释 |
| [G13](#g13) | Ceph RBD 顺序写入触发对象回调断言 | `rbd_img_obj_callback`、`handle_reply` | `bt`、`dis`、`gdb x/20xg` | 定位断言 |
| [G14](#g14) | perf 遍历同组事件时 CPU 软锁死 | `perf_iterate_sb`、`sibling_list` | `struct perf_event`、`bt 3284533` | 竞态假设 |
| [G15](#g15) | 无线驱动两次空指针异常落在不同模块 | `rtl92ee_set_desc`、`halbtc_get_rfreg` | `bt -l` | 区分样本 |
| [G16](#g16) | mpt3sas 关机或卸载期间提交命令崩溃 | `scsih_qcmd`、`remove_host` | `struct MPT3SAS_ADAPTER` | 评审质疑 |
| [G17](#g17) | 软件 RDMA 在释放对象时发生异常 | `rxe_elem_release`、`rxe_responder` | `bt`、`mod -s`、`dis -lr` | 待上游验证 |
| [G18](#g18) | Lustre 断开 RDMA 连接时工作线程低地址缺页 | `rdma_cm`、`process_one_work` | `bt`、异常 RIP | 厂商内核 |
| [G19](#g19) | lpfc 完成队列工作线程空指针异常 | `lpfc_sli4_cq_get`、`lpfc_sli4_hba_process_cq` | `bt`、异常 RIP | 定位调用者 |
| [G20](#g20) | ARM64 看门狗复位时 CPU 空闲，队列里仍有任务 | `swapper/0`、`rcu_sched` | `runq -c 0`、`bt` | 快照边界 |

## A　明确提到转储的故障分析

<a id="a1"></a>

### A1　zram 换出时 kswapd0 崩溃

2025-04-20 · Misbah Anjum N · [OOPs: Kernel access of bad area during zram swap write - kswapd0 crash](https://lore.kernel.org/all/89bfdedb74416156423d36d28c5b92e9@linux.ibm.com/) · [完整讨论](https://lore.kernel.org/all/89bfdedb74416156423d36d28c5b92e9@linux.ibm.com/T/) · [修复邮件](https://lore.kernel.org/linux-mm/20250504110650.2783619-1-senozhatsky@chromium.org/)

- **现场**　PowerPC 6.15-rc1 的虚拟机在内存回收时 Oops，rc2 也能复现。报告者用匹配的 `vmlinux` 打开 `vmcore`，`bt` 显示 NIP 落在 `memcpy_power7`，LR 指向 `zs_obj_write`。沿栈向上还能看到 `zram_write_page` 和 `swap_writepage`。
- **判断**　关键是调用者传给复制函数的长度。分配器的大小类别可以大于实际对象，用前者判断是否跨页、用后者计算剩余长度，会把本可放在第一页的对象误判为跨页，导致第二段长度下溢。
- **处理**　补丁统一按实际对象长度计算。[5 月 19 日复测](https://lore.kernel.org/all/29cec5ca090a1b833c6a68d103ef9e15@linux.ibm.com/)确认该 KVM 客户机不再 panic，Avocado-VT 功能测试通过。 [主线提交 `02f5bf89f0b0`](https://github.com/torvalds/linux/commit/02f5bf89f0b0a50f821425932a3590eeb9f193ac)

<a id="a2"></a>

### A2　EEVDF 有可运行任务却选不到下一个任务

2025-11-03 · Zicheng Qu · [sched/eevdf: Fix NULL deref when avg_vruntime nears overflow](https://lore.kernel.org/all/20251103130441.1013188-1-quzicheng@huawei.com/) · [完整讨论](https://lore.kernel.org/all/20251103130441.1013188-1-quzicheng@huawei.com/T/)

- **现场**　6.6.0+ 的部分转储中，`bt` 定位到 `pick_next_task_fair+923`。作者用 `p runqueues` 找到相应 CPU 的运行队列，再用 `struct -o rq.cfs` 和 `struct cfs_rq` 查看公平调度队列。`nr_running` 为 3，但 `avg_vruntime` 已接近有符号 64 位整数下限。
- **判断**　作者逐项对照 `sched_entity` 的虚拟运行时间和权重，发现判断任务是否有资格运行的乘法可能溢出，让所有候选都落选。这里的 `avg_vruntime` 字段存的是加权和，不能直接当平均值读。
- **处理**　讨论中 Peter Zijlstra 指出，单调递增的基准跟不上可能后退的平均值。主线改用随平均值移动的 `zero_vruntime`，随后又[修正单任务场景的跟踪](https://github.com/torvalds/linux/commit/b3d99f43c72b56cf7a104a364e7fb34b0702828b)。原帖方案与合入版本有区别。 [主线提交 `79f3f9bedd14`](https://github.com/torvalds/linux/commit/79f3f9bedd149ea438aaeb0fb6a083637affe205)

<a id="a3"></a>

### A3　RCU 软锁死，告警 CPU 和停滞 CPU 不同

2024-12-07 · MengEn Sun · [Softlock up of rcu_sched has been detect](https://lore.kernel.org/all/1733590109-12926-1-git-send-email-mengensun@tencent.com/) · [完整讨论](https://lore.kernel.org/all/1733590109-12926-1-git-send-email-mengensun@tencent.com/T/)

- **现场**　5.4.241 的 `vmcore` 中，CPU 14 的 `rcu_sched` 被 watchdog 打断并进入 panic。报告者发现 CPU 141 未报告静止状态，切换到 `bt -c 141`，越过保存现场的 NMI 栈，看到 `vprintk_emit` 和 `rcu_check_gp_kthread_starvation`。
- **判断**　报告者推测 CPU 141 持有 `rcu_node` 锁输出慢速串口日志，拖住 CPU 14。两份栈说明它们当时分别在做什么，单次快照不能量出持锁时长。
- **处理**　[Paul E. McKenney 的回复](https://lore.kernel.org/all/c69c28bf-88a7-4ba8-a544-48dd361f9ead@paulmck-laptop/)指向主线已有的延迟打印改动。该线程没有原机器的修复后复测，不能据此断言这台机器的根因已证实。 [回复提到的主线提交 `1ecd9d68eb44`](https://github.com/torvalds/linux/commit/1ecd9d68eb44e4b7972aee2840eb4fdf29b9de2b)

<a id="a4"></a>

### A4　RAID5 整机卡住，超级块写入等不到完成

2024-03-01 · Junxiao Bi · [6.7.1: md: raid5 hang and unresponsive system; successfully bisected](https://lore.kernel.org/all/739634c3-3e21-44dd-abb1-356cf54e54fd@oracle.com/) · [完整讨论](https://lore.kernel.org/all/20240223202220.11776-1-dan@danm.net/T/)

- **现场**　线程从 6.7.1 回归开始，Junxiao Bi 实际分析的是 6.8.0-rc5 的 `vmcore`。他从 `ps -m` 中的不可中断任务追到 `bt 876`，再沿 `bio`、`blk_mq_hw_ctx.fq` 查到刷新队列。请求还在等待，`flush_data_in_flight = 1`，而专用 `flush_rq` 处于 `MQ_RQ_IDLE`。
- **判断**　起初怀疑块层或底层设备。[后续分析](https://lore.kernel.org/all/d3cdebfe-17c0-4f61-9ad9-71d9de2339b2@oracle.com/)发现，`md0_reclaim` 等超级块写入完成才能清标志，最后一次刷新又等另一笔 I/O。那笔 I/O 暂存在 `md0_raid5` 的 plug 里，线程却一直等待同一标志清除，无法把它发出去。
- **处理**　[报告者复测](https://lore.kernel.org/all/20240310051321.9812-1-dan@danm.net/)表示试验补丁让问题不再复现。主线采用的做法是恢复检查后若标志仍在，本轮先跳过发 I/O，等线程被唤醒后再处理。 [主线提交 `151f66bb618d`](https://github.com/torvalds/linux/commit/151f66bb618d1fd0eeb84acb61b4a9fa5d8bb0fa)

<a id="a5"></a>

### A5　探针处理函数拿到空寄存器指针

2020-07-28 · Muchun Song · [kprobes: fix NULL pointer dereference at kprobe_ftrace_handler](https://lore.kernel.org/lkml/20200728064536.24405-1-songmuchun@bytedance.com/)

- **现场**　服务器 panic 后，作者在 kdump 中用 `dis tcpa_statistic_send -r` 反汇编被探测函数。入口实际调用 `ftrace_caller`，而处理函数期望的是会保存寄存器的 `ftrace_regs_caller`。
- **判断**　这解释了第四个参数 `regs` 为什么为空。排查继续追到模块卸载时探针虽被标为失效，过滤器里的地址却未清理。模块重新加载后，入口调用与探针的要求不一致。
- **处理**　模块退出时解除探针。另有[后续修正](https://github.com/torvalds/linux/commit/b0399092ccebd9feef68d4ceb8d6219a8c0caa05)避免重复解除已失效的探针。遇到动态改写的函数入口，应对照转储中的实际指令。 [主线提交 `0cb2f1372baa`](https://github.com/torvalds/linux/commit/0cb2f1372baa60af8456388a574af6133edd7d80)

<a id="a6"></a>

### A6　定时器链表损坏，回查到 qla2xxx

2018-02-12 · Himanshu Madhani · [qla2xxx: Fix NULL pointer crash due to active timer for ABTS](https://lore.kernel.org/linux-scsi/20180212182814.4541-1-himanshu.madhani@cavium.com/)

- **现场**　系统在通用定时器代码崩溃。作者从异常指令用到的 `%r8` 找到只有一个条目的链表，用 `rd` 逐层检查条目及其引用的数据，发现驱动内的 `abort` 字符串。
- **判断**　字符串只提供方向。作者再用 `struct -ox srb_iocb` 核对布局，验证该样本中 `srb_t` 基址加 `0xf8` 正好落到异常定时器，才把链表节点关联到异步中止命令。
- **处理**　驱动在 `qla24xx_abort_sp_done()` 中先删除仍在运行的定时器，再通知等待方完成。偏移量依赖具体构建，不能拿 `0xf8` 套其他转储。 [主线提交 `1514839b3664`](https://github.com/torvalds/linux/commit/1514839b366417934e2f1328edb50ed1e8a719f5)

[返回症状索引](#index)

## B　有 crash 输出的崩溃与异常

<a id="b1"></a>

### B1　RDMA 创建队列时在低地址触发页故障

2016-09-29 · Steve Wise · [IB/core: correctly handle rdma_rw_init_mrs() failure](https://lore.kernel.org/linux-rdma/20160929143217.F2C8DE0BD1@smtp.ogc.us/)

- **现场**　日志把 `0x98` 报为 NULL 解引用。`bt` 显示 `crash_kexec` 下方的异常 RIP 是 `ib_create_qp+427`，调用来自 NVMe/RDMA。寄存器 RBX 为 `0xfffffffffffffff4`，按有符号数解释是 −12。
- **判断**　结合源码发现，`rdma_rw_init_mrs()` 失败后，代码把错误编码进 `qp` 却继续访问其成员。低故障地址也可能来自错误指针加字段偏移。
- **处理**　失败分支立即返回 `ERR_PTR(ret)`。排查同类故障时，先核对异常指令的基址寄存器，再判断是否真是空指针。 [主线提交 `b6bc1c731f0b`](https://github.com/torvalds/linux/commit/b6bc1c731f0b985e91f618561fc82c6e252dfaf4)

<a id="b2"></a>

### B2　KVM 宿主机更新虚拟中断路由时 panic

2022-03-09 · Yi Wang · [KVM: SVM: fix panic on out-of-bounds guest IRQ](https://lore.kernel.org/kvm/20220309113025.44469-1-wang.yi59@zte.com.cn/)

- **现场**　`bt` 顶部是 `machine_kexec`、`crash_kexec` 和页故障处理，首个异常 RIP 落在 `svm_update_pi_irte+227`。下面的 `kvm_irq_routing_update` 和 `kvm_set_irq_routing` 给出了业务路径。
- **判断**　作者对照 SVM 的路由表访问发现，传入的 `guest_irq` 可能没有对应的有效路由。`vcpu8` 是当时的线程名，故障发生在宿主机 KVM 代码。
- **处理**　在访问路由项前检查索引范围和对应链表是否为空，无可用路由时退出该路径。 [主线提交 `a80ced6ea514`](https://github.com/torvalds/linux/commit/a80ced6ea514000d34bf1239d47553de0d1ee89e)

<a id="b3"></a>

### B3　ice 网卡重建失败后仍访问队列映射

2026-04-28 · Petr Oros · [ice: fix NULL pointer dereference in ice_reset_all_vfs()](https://lore.kernel.org/netdev/20260427-jk-iwl-net-petr-oros-fixes-v1-5-cdcb48303fd8@intel.com/)

- **现场**　固件更新期间，`bt` 显示 `ice_reset_all_vfs` 进入重建后的配置流程，异常点访问 `vsi->txq_map[0]`。`struct ice_vsi` 显示收发队列数量仍为 `0x10`，但 `txq_map` 和 `rxq_map` 均为零。
- **判断**　另一任务的栈显示 NVM 访问。对照清理路径，VSI 重建失败时已经拆掉映射，批量重置流程却忽略返回值。只看队列数量会错判资源仍然可用。
- **处理**　失败时跳过后续配置并保留 VF 禁用状态。补丁防止二次空指针崩溃，固件更新期间的重建失败仍可能发生。 [主线提交 `54ef02487914`](https://github.com/torvalds/linux/commit/54ef02487914c24170c7e1c061e45212dc55365e)

<a id="b4"></a>

### B4　ARM64 寄存器为零，转储里的同一字段却非空

2025-10-01 · Yuan Chen · [tracing: Fix race condition in kprobe initialization causing NULL pointer dereference](https://lore.kernel.org/linux-trace-kernel/20251001022025.44626-1-chenyuan_fl@163.com/)

- **现场**　异常点前一条 `ldr` 从 `x24 + 120` 读入 `x21`。`struct trace_event_call -o` 证实偏移 120 对应 `perf_events`。异常时 `x21 = 0`，但用 `x24` 查看对象时，该字段已有有效指针。
- **判断**　寄存器记录此前那次加载，转储反映稍后的内存状态。作者结合探针启用路径，判断另一 CPU 可能先看到启用标志，还看不到初始化写入。
- **处理**　补丁在标志发布和读取处配对使用 release/acquire 语义。[维护者回复](https://lore.kernel.org/linux-trace-kernel/20251002075924.6c97aaf0ecb9500418c87680@kernel.org/)确认按修复处理。 [主线提交 `9cf9aa7b0acf`](https://github.com/torvalds/linux/commit/9cf9aa7b0acfde7545c1a1d912576e9bab28dc6f)

<a id="b5"></a>

### B5　ACPI 节能线程清 CPU 位图时访问非法地址

2024-08-25 · Seiji Nishikawa · [ACPI: acpi_pad: fix crash in exit_round_robin()](https://lore.kernel.org/linux-acpi/20240825141352.25280-1-snishika@redhat.com/)

- **现场**　`acpi_pad/14` 报页故障。`dis -lr` 显示故障指令为 `lock btr`，用 `sym` 确认目标是 `pad_busy_cpus_bits`，再查 `px tsk_in_cpu[14]` 得到 `0xffffffff`。
- **判断**　该值表示尚未分配 CPU 的哨兵值 `-1`。将它当作位编号使用，会让位操作访问位图之外的地址。
- **处理**　清位前先判断 CPU 编号有效。[维护者回复](https://lore.kernel.org/linux-acpi/CAJZ5v0jOJum_D2=0afjUWVo8ZRG6Vbe8cYChDBHPHFF7jsVcBw@mail.gmail.com/)还说明了为什么一并跳过重复写回 `-1`。 [主线提交 `0a2ed70a549e`](https://github.com/torvalds/linux/commit/0a2ed70a549e61c5181bad5db418d223b68ae932)

<a id="b6"></a>

### B6　iSCSI 超时路径判空后仍崩溃

2021-02-07 · Mike Christie · [libiscsi: fix iscsi_task use after free](https://lore.kernel.org/linux-scsi/20210207044608.27585-4-michael.christie@oracle.com/)

- **现场**　4.18 测试环境出现空指针异常。`dis -l iscsi_eh_cmd_timed_out+0x15e` 把访问定位到任务时间戳的比较，`struct scsi_cmnd` 中 `SCp.ptr` 已为零。
- **判断**　超时处理刚取到非空任务，另一个 CPU 上的完成路径就可能放掉最后一个引用并清空指针。函数入口的判空只说明读取当时的值。
- **处理**　补丁在完成路径使用的 `back_lock` 保护下取得任务引用，使用结束后释放。原信特别说明了对同系列前一补丁的依赖。 [主线提交 `14936b1ed249`](https://github.com/torvalds/linux/commit/14936b1ed249916c28642d0db47a51b085ce13b4)

<a id="b7"></a>

### B7　OCFS2 异步 I/O 提交后访问已释放对象

2018-04-10 · Changwei Ge · [ocfs2: don't use iocb when EIOCBQUEUED returns](https://lore.kernel.org/ocfs2-devel/1523361653-14439-1-git-send-email-ge.changwei@h3c.com/) · [作者解释释放时序](https://lore.kernel.org/ocfs2-devel/HK2PR06MB0452A74B87C5FA31FF944C80D5990@HK2PR06MB0452.apcprd06.prod.outlook.com/)

- **现场**　写路径触发 BUG，栈包含 `aio_run_iocb` 和 `ocfs2_file_write_iter`。`struct -x kiocb` 显示 `ki_complete`、`ki_flags` 等多个字段为零。
- **判断**　单看零值无法证明对象已释放。作者在讨论中补充了 `dio_complete → aio_complete → kiocb_free` 路径，解释异步完成为什么可能早于提交方的后续检查。
- **处理**　读写两条路径改用预先保存的 `direct_io`。收到 `-EIOCBQUEUED` 后，断言不再回读 `iocb->ki_flags`。 [主线提交 `9e985787750d`](https://github.com/torvalds/linux/commit/9e985787750db8aae87f02b67e908f28ac4d6b83)

<a id="b8"></a>

### B8　bcache 等待队列出现链表损坏

2023-06-15 · Mingzhe Zou · [bcache: fixup btree_cache_wait list damage](https://lore.kernel.org/linux-block/20230615121223.22502-7-colyli@suse.de/)

- **现场**　作者分别检查报错中的三个节点。表头前后链指向同一地址，另一个节点的两个指针均为零，还有一个地址不可读。调用栈经过 `prepare_to_wait` 和 `mca_cannibalize_lock`。
- **判断**　链表的 `next->prev` 已无法指回预期前驱。结合多线程争用缓存节点的路径，作者发现等待者退出时可能仍挂在队列上。不可读的地址本身不足以判断释放发生在哪里。
- **处理**　释放等待对象前调用 `finish_wait()` 将其摘链，并释放分配锁、唤醒其他等待者。 [主线提交 `f0854489fc07`](https://github.com/torvalds/linux/commit/f0854489fc07d2456f7cc71a63f4faf9c716ffbe)

<a id="b9"></a>

### B9　页分配器 BUG 只在部分内存布局上出现

2018-03-03 · Daniel Vacek · [mm/page_alloc: fix memmap_init_zone pageblock alignment](https://lore.kernel.org/linux-mm/0485727b2e82da7efbce5f6ba42524b429d0391a.1520011945.git.neelx@redhat.com/)

- **现场**　`log` 和 `bt -r` 指向同一批页描述符。`kmem -p` 显示，RAM 从 `0x7b788000` 开始，向下对齐到 2 MiB 页块首部 `0x7b600000` 后，该处页标志全零。作者还列出了改动前后的对照。
- **判断**　初始化跳过了空洞附近的一段页描述符，分配器却按页块首尾的标志比较 zone，于是触发断言。原信还用了 `page_init_bug` 辅助命令，不能假设标准 `crash` 自带它。
- **处理**　最初的对齐补丁在样本上有效，后来因可能造成启动死循环被[回退](https://github.com/torvalds/linux/commit/3e04040df6d4613a8af5a80882d5f7f298f49810)。作者又发了[撤销跳过 PFN 优化的邮件](https://lore.kernel.org/linux-mm/20180316143855.29838-1-neelx@redhat.com/)，对应[后续提交](https://github.com/torvalds/linux/commit/f59f1caf72ba00d519c793c3deb32cd3be32edc2)。 [最初提交，已回退 `864b75f9d6b0`](https://github.com/torvalds/linux/commit/864b75f9d6b0100bb24fdd9a20d156e7cda9b5ae)

<a id="b10"></a>

### B10　读网卡速度或双工状态时 panic

2022-02-17 · Suresh Kumar · [net-sysfs: add check for netdevice being present to speed_show](https://lore.kernel.org/netdev/20220217015518.62719-1-sureshks@redhat.com/)

- **现场**　2022 年的 mlx5 案例中，设备已开始关闭，`bt` 却显示 `speed_show` 继续调用驱动，最终在 `dma_pool_alloc` 出错。`net_device.state = 0x5`，有 START 和 NOCARRIER，缺少 PRESENT。
- **判断**　第一版修复在 `speed_show` 增加设备存在性检查。[2024 年 Jamie Bainbridge 的另一封邮件](https://lore.kernel.org/netdev/8bae218864beaa44ed01628140475b9bf641c5b0.1724393671.git.jamie.bainbridge@gmail.com/)记录了不同驱动上的 `duplex_show → qed_get_current_link`，用 `struct net_device.state` 读到同样的值 5。
- **处理**　两封邮件对照后可见，只保护一个 sysfs 入口仍会漏掉其他调用者。[后续提交](https://github.com/torvalds/linux/commit/a699781c79ecf6cfe67fb00a0331b4088c7c8466)把检查下移到 ethtool 的公共查询路径。 [主线提交 `4224cfd7fb65`](https://github.com/torvalds/linux/commit/4224cfd7fb6523f7a9d1c8bb91bb5df1e38eb624)

[返回症状索引](#index)

## C　有 crash 输出的卡死与死锁

<a id="c1"></a>

### C1　RAID10 校验时所有 I/O 堵住

2026-03-03 · Josh Hunt · [md/raid10: fix deadlock with check operation and nowait requests](https://lore.kernel.org/linux-raid/20260303005619.1352958-1-johunt@akamai.com/)

- **现场**　阵列校验遇到 NOWAIT 请求时，重同步线程卡在 `raise_barrier`，写回线程卡在 `wait_barrier`。同一阵列的 `barrier = 1`、`nr_waiting = 15`、`nr_queued = 0`，最异常的是 `nr_pending = -41`。
- **判断**　重同步要等计数归零。NOWAIT 请求提前失败时没有增加计数，清理时却走正常完成流程，额外减了一次。重复失败使计数跌到负数。
- **处理**　失败分支改为 `free_r10bio()`，避免不配对的递减。[维护者回复](https://lore.kernel.org/linux-raid/54af459e-2671-417b-bc9f-2b13f111f749@fnnas.com/)确认调整提交说明后已接收。 [主线提交 `7d96f3120a7f`](https://github.com/torvalds/linux/commit/7d96f3120a7fb7210d21b520c5b6f495da6ba436)

<a id="c2"></a>

### C2　bcache 根节点锁长期无人释放

2023-11-20 · Mingzhe Zou · [bcache: fixup lock c->root error](https://lore.kernel.org/linux-block/20231120052503.6122-7-colyli@suse.de/)

- **现场**　作者从 `cache_set.root` 找到根节点及其锁。根锁计数异常，遍历可回收节点链表又发现一个节点计数为 1。两个异常分布在不同对象上。
- **判断**　线程等的是旧根 A，等待期间另一线程把根改成 B。前者最终锁住 A，却通过最新的 `c->root` 解锁 B。具体计数编码随内核版本变化，关键是加锁和解锁的对象身份不同。
- **处理**　先保存节点指针，拿锁后重新验证它仍是当前根。若已变化，释放手中的旧节点再重试，解锁也使用同一指针。 [主线提交 `e34820f98451`](https://github.com/torvalds/linux/commit/e34820f984512b433ee1fc291417e60c47d56727)

<a id="c3"></a>

### C3　PCI 故障恢复时多个进程进入不可中断睡眠

2022-04-26 · Manish Chopra · [bnx2x: fix napi API usage sequence](https://lore.kernel.org/netdev/20220426153913.6966-1-manishc@marvell.com/)

- **现场**　从 `ps` 的 UN 任务中选出负责恢复的 `eehd`。`bt 213` 经过 `bnx2x_io_slot_reset → bnx2x_netif_stop → napi_disable → msleep`，`dis -ls` 把睡眠位置对应到等待 NAPI 状态位的循环。
- **判断**　再对照 PCI 错误日志，发现较早的 `error_detected` 已删除 NAPI，稍后的 `slot_reset` 却还想禁用它。恢复线程持有 RTNL 锁，其他网络操作也受阻。
- **处理**　驱动改为先禁用、再删除 NAPI。邮件包含报告者的 `Tested-by`，并有[接收通知](https://lore.kernel.org/netdev/165110761247.23759.5826870759764197211.git-patchwork-notify@kernel.org/)。 [主线提交 `af68656d66ed`](https://github.com/torvalds/linux/commit/af68656d66eda219b7f55ce8313a1da0312c79e1)

<a id="c4"></a>

### C4　mlx5e 流规则下发与邻居更新相互等待

2023-05-25 · Chris Mi · [net/mlx5e: Prevent encap offload when neigh update is running](https://lore.kernel.org/netdev/20230525034847.99268-3-saeed@kernel.org/)

- **现场**　一份任务栈停在 `mlx5e_attach_encap` 获取互斥锁，另一份在 `mlx5e_take_all_encap_flows` 等待完成事件。前者安装带多个封装的流，后者正在更新邻居。
- **判断**　第一个封装已让更新线程看见该流。安装线程还要再次取得 `encap_tbl_lock` 才能完成剩余封装，更新线程却持锁等待该流的 `init_done`。
- **处理**　将锁移到封装循环外，避免邻居更新看到只完成了一部分的流。分析此类问题时，完成事件的发出方也要画进等待关系。 [主线提交 `37c3b9fa7ccf`](https://github.com/torvalds/linux/commit/37c3b9fa7ccf5caad6d87ba4d42bf00be46be1cf)

<a id="c5"></a>

### C5　s390 大量挂载 LUN 时卡在自旋锁

2017-10-13 · Steffen Maier · [zfcp: fix erp_action use-before-initialize in REC action trace](https://lore.kernel.org/linux-scsi/20171013134007.54534-1-maier@linux.vnet.ibm.com/)

- **现场**　并发接入大量 LUN 时，`bt 17723` 显示恢复线程在跟踪代码中等待自旋锁。查看 `zfcp_unit` 得到 `erp_action` 的 `adapter`、`port` 和 `unit` 均为零。
- **判断**　在这台 s390 上，内核能读低地址的 lowcore，空父指针未立即触发页故障，反而使代码尝试获取错误的锁。对象已被其他线程看见，嵌入的恢复结构却尚未完整初始化。
- **处理**　先初始化父指针，再将对象挂入可访问的链表。后续重置各字段时保留父指针，避免整体清零重新打开竞态窗口。 [主线提交 `ab31fd0ce65e`](https://github.com/torvalds/linux/commit/ab31fd0ce65ec93828b617123792c1bb7c6dcc42)

[返回症状索引](#index)

## D　转储本身的误导信息

<a id="d1"></a>

### D1　PowerPC 的 vmcore 显示只剩一颗 CPU 在线

2021-12-07 · Hari Bathini · [ppc64/fadump: fix inaccurate CPU state info in vmcore generated with panic](https://lore.kernel.org/linuxppc-dev/20211207103719.91117-2-hbathini@linux.ibm.com/)

- **现场**　panic 后生成的固件辅助转储中，`p -x __cpu_online_mask` 的低位是 `0x2`，而 `p -x __cpu_active_mask` 是 `0xff`。按前者处理，其他 CPU 的寄存器就会被忽略。
- **判断**　作者追到 panic 通知链之前的停核流程。其他 CPU 已被标记为离线，固件仍采集了它们的寄存器。因而不能据在线掩码推断事发前只有一颗 CPU 工作。
- **处理**　修复调整 fadump 的停核路径，避免常规停核流程影响寄存器后处理。此例解释转储为何缺少上下文，不能据此判断最初触发 panic 的原因。 [主线提交 `06e629c25daa`](https://github.com/torvalds/linux/commit/06e629c25daa519be620a8c17359ae8fc7a2e903)

[返回症状索引](#index)

## E　故障分析与主线提交对照（26）

大部分案例可直接对照主线修复。E21 链接同类死锁，E26 是报告者回溯的已有修复。

<a id="e1"></a>

### E1　NFSv4 卸载后，异步 RPC 访问已释放的槽位

2021-11-01 · Scott Mayhew · [Fix nfs4_slot use-after-free by FREE_STATEID](https://lore.kernel.org/all/20211101200623.2635785-1-smayhew@redhat.com/T/)

- **现场**　两份 vmcore 的异常点不同。第一份沿 `rpc_task.tk_calldata` 找到槽位，`kmem` 报空闲链指针异常。另一份开启了 SLUB 调试，槽位多个字段被 `0x6b` 填充。
- **检查**　`bt`、`kmem`、`nfs4_slot`。
- **主线修复**　卸载已销毁会话槽位表，异步 FREE_STATEID 回调仍在使用它。主线让任务持有 `nfs_client` 引用，在释放回调中归还。两份样本相互印证，比单看一次异常 RIP 更有说服力。 [主线提交 `576acc259146`](https://github.com/torvalds/linux/commit/576acc259146af848cec0940f573f7125a116b9f)

<a id="e2"></a>

### E2　NFS 写回时从 folio 反查 inode 崩溃

2023-07-26 · Scott Mayhew · [NFS: Fix potential oops in nfs_inode_remove_request()](https://lore.kernel.org/all/ZMEi+%2F3cmz3Vl7lq@aion/)

- **现场**　从提交数据找到 inode。两个文件的 `f_mapping` 都等于其 `i_data` 地址，另一任务的 folio 也指向这里。唯独故障请求的 `folio.mapping` 已为零。
- **检查**　`kmem`、`file.f_mapping`、`folio.mapping`。
- **主线修复**　清除私有数据后，其他线程可以清掉映射。修复把取得 inode 的时机提前，避免再通过已经失效的映射取 `host`。 [主线提交 `6a6d4644ce93`](https://github.com/torvalds/linux/commit/6a6d4644ce935ddec4f76223ac0ca68da56bd2d3)

<a id="e3"></a>

### E3　NFSD 在卸载 rpc_pipefs 后访问地址 0x68

2020-07-13 · Scott Mayhew · [nfsd: avoid a NULL dereference in __cld_pipe_upcall()](https://lore.kernel.org/all/20200713135220.GB4452@aion.usersys.redhat.com/)

- **现场**　指令先从偏移 `0x108` 载入 `rpc_pipe.dentry`，再从 `RAX + 0x68` 读取 `dentry.d_sb`。异常时 RAX 为零，故障地址恰好等于第二个偏移。
- **检查**　`bt`、`dis -lr`、字段偏移。
- **主线修复**　卸载会清空 `dentry`。这里只是为了反查 `nfsd_net`，修复改为由已经持有该对象的调用者直接传入。 [主线提交 `df60446cd1fb`](https://github.com/torvalds/linux/commit/df60446cd1fb487becd1f36f4c0da9e0e523c0cf)

<a id="e4"></a>

### E4　NFS 本地写入触发凭据释放断言

2025-08-05 · Mike Snitzer · [xfstests cause nfs crash, kernel BUG at kernel/cred.c:104!](https://lore.kernel.org/all/aJKUHsz79TOHHQE7@kernel.org/)

- **现场**　异常寄存器中的地址、从 `nfsd_file.nf_file` 追到的 `file.f_cred` 和任务凭据地址相同，符合 `cred == current->cred` 断言。
- **检查**　`bt -F`、`rd`、`task -R cred`。
- **主线修复**　NFS 本地 I/O 先释放了页面 I/O 数据，文件缓存可能立即回收仍在使用的凭据。修复先恢复原凭据。后来同类问题再次出现，[后续提交](https://github.com/torvalds/linux/commit/3af870aedbff10bfed220e280b57a405e972229f)把凭据切换限制在每次读写调用内。 [主线提交 `992203a1fba5`](https://github.com/torvalds/linux/commit/992203a1fba51b025c60ec0c8b0d9223343dea95)

<a id="e5"></a>

### E5　OCFS2 同一目录项出现两把锁

2019-05-07 · Changwei Ge · [fs/ocfs2: fix race in ocfs2_dentry_attach_lock](https://lore.kernel.org/all/HK2PR02MB39247F75C88774D6AA6DCC04D5310@HK2PR02MB3924.apcprd02.prod.outlook.com/)

- **现场**　从 vmcore 的两个锁资源地址反查到两个不同的分配对象。线程在第一把锁上增加读持有计数，却经被替换的目录项指针在第二把锁上递减。
- **检查**　`kmem`、`struct ocfs2_dentry_lock`。
- **主线修复**　两个线程都曾看到 `d_fsdata` 为空。第二把锁的读计数已经为零，再解锁即 panic。修复让并发安装锁对象的线程重新核对目录项，复用已安装的对象。 [主线提交 `be99ca271697`](https://github.com/torvalds/linux/commit/be99ca2716972a712cde46092c54dee5e6192bf8)

[返回 E 组索引](#table-e) · [全部症状](#index)

<a id="e6"></a>

### E6　OCFS2 移动区间时复制到脏页

2018-08-17 · Larry Chen · [fix crash on ocfs2_duplicate_clusters_by_page](https://lore.kernel.org/all/7edf8996-1cf2-8238-ef90-f82f60b682d4@suse.com/)

- **现场**　异常 RIP 为 `ocfs2_duplicate_clusters_by_page+822`，下方是移动区间和整理碎片的路径。报告者在并发写入和删除场景复现，应用试验补丁后未再观察到故障。
- **检查**　`bt`。
- **主线修复**　复制路径遇到还没完成写回的脏页。修复先解锁并等待页面不再为脏，再继续处理。原信还保留了作者对测试覆盖范围的说明。 [主线提交 `69eb7765b9c6`](https://github.com/torvalds/linux/commit/69eb7765b9c6902444c89c54e7043242faf981e5)

<a id="e7"></a>

### E7　Btrfs 分配系统块组时两个事务互等

2021-06-23 · Filipe Manana · [btrfs: fix deadlock with concurrent chunk allocations involving system chunks](https://lore.kernel.org/all/CAL3q7H4=+7KhC=mE9uHOeN2WDrhVj+Uz_8t_Gvyt_N9rL_KhKA@mail.gmail.com/)

- **现场**　从任务 1214 的 `journal_info` 找到事务句柄，读到 `chunk_bytes_reserved = 393216`。再检查事务总预留和另一任务的栈，确认有尚未完成创建的系统块组。
- **检查**　`bt -FF`、`task -R journal_info`、`struct`。
- **主线修复**　一方等另一方完成创建，后者继续分配时又受前者阻塞。主线先撤销引入等待的改动，随后[调整分配阶段](https://github.com/torvalds/linux/commit/79bd37120b149532af5b21953643ed74af69654f)，处理原本的系统块数组耗尽问题。 [主线提交 `1cb3db1cf383`](https://github.com/torvalds/linux/commit/1cb3db1cf383a3c7dbda1aa0ce748b0958759947)

<a id="e8"></a>

### E8　ReiserFS 挂载时配额加载与工作线程互等

2017-02-15 · Ben Hutchings · [reiserfs: Unlock superblock before calling reiserfs_quota_on_mount()](https://lore.kernel.org/all/lsq.1487198500.391740971@decadent.org.uk/)

- **现场**　从 UN 状态的工作线程找到锁地址，读取 `rt_mutex.owner` 并识别低位标志，再回查持锁任务的栈，落在挂载时加载配额的路径。
- **检查**　`ps`、`bt`、`rd`、`struct rt_mutex`。
- **主线修复**　挂载方持有超级块锁等待工作线程，工作线程又需要同一把锁。修复在调用配额加载之前先解锁。这里的 owner 编码只适用于该版本。 [主线提交 `420902c9d086`](https://github.com/torvalds/linux/commit/420902c9d086848a7548c83e0a49021514bd71b7)

<a id="e9"></a>

### E9　RAID6 复用条带时批次指针仍未清空

2017-05-08 · Stephane Thiell · [BUG_ON(sh->batch_head) in init_stripe()](https://lore.kernel.org/all/D70C6DBD-6B79-4FBE-A22D-8BC2E17CC2EB@stanford.edu/T/)

- **现场**　vmcore 中的 RIP 指向 `raid5_get_active_stripe`，源码行却指向内联的 `init_stripe()` 对 `sh->batch_head` 的断言。线程还对比了多份转储的条带状态。
- **检查**　`bt`、`l`、`ps`。
- **主线修复**　把条带挂入批次链表与更新 `batch_head` 之间有竞态。主线把指针赋值纳入 `batch_lock`。报告者在两台 Lustre 服务器上运行试验补丁 15 天未复现。 [主线提交 `3664847d95e6`](https://github.com/torvalds/linux/commit/3664847d95e60a9a943858b7800f8484669740fc)

<a id="e10"></a>

### E10　MD 阵列拆除时位图写回调访问空指针

2021-04-12 · Song Liu · [md/bitmap: wait for bitmap writes to complete during the tear down sequence](https://lore.kernel.org/all/CAPhsuW4S-FERHGfj6ENC3K70+9tMsupWVmc9yhLoLWB6qX0jMA@mail.gmail.com/)

- **现场**　完成回调访问 `mddev` 时崩溃。回信逐项检查 `bitmap_info.external = 1`、`in_sync = 1`、`sb_flags` 和只读状态，解释了为何普通超级块同步点没有兜住这次写入。
- **检查**　`bt`、`struct mddev`。
- **主线修复**　最后一次位图后台处理还能发出新写入。对外部位图，拆除流程必须等它们完成，才能解除 `rdev` 与 `mddev` 的关联。 [主线提交 `404a8ef51258`](https://github.com/torvalds/linux/commit/404a8ef512587b2460107d3272c17a89aef75edf)

[返回 E 组索引](#table-e) · [全部症状](#index)

<a id="e11"></a>

### E11　bcache 注册失败后在清理路径再次崩溃

2024-11-27 · liequan che · [bcache:fix oops in cache_set_flush](https://lore.kernel.org/all/CAAsfc_pK8JYE4Abaxj5ea-D2R2hCWWE2Cupq3u0hNDv_eXwc6g@mail.gmail.com/)

- **现场**　ARM64 的 `dis cache_set_flush+0x94` 显示向基址加 512 的位置写入。现场发生在坏盘数据引发注册失败后的清理阶段。
- **检查**　`bt`、`dis`。
- **主线修复**　分配函数不返回 NULL，并不保证执行过分配。注册可能在根节点创建前退出。主线恢复 `IS_ERR_OR_NULL` 判断，不能仅排除错误指针。 [主线提交 `b2e382ae12a6`](https://github.com/torvalds/linux/commit/b2e382ae12a63560fca35050498e19e760adf8c0)

<a id="e12"></a>

### E12　bcache 检查线程未结束，主线程先退出

2022-02-23 · Coly Li · [bcache: fixup multiple threads crash](https://lore.kernel.org/all/fbc725bf-0786-87a1-cb2c-7f1b6b63e47e@suse.de/)

- **现场**　在 `bch_btree_node_read_done+489` 处出现异常。回信从当前 B 树节点追到父节点，对照各自的 `c` 指针和并行检查线程的退出条件。
- **检查**　`bt`、`struct btree.parent`。
- **主线修复**　任一线程报告缓存错误都能设置 `CACHE_SET_IO_DISABLE`，它并不表示所有线程已经退出。主线让主线程等到所有检查线程停止。 [主线提交 `887554ab9658`](https://github.com/torvalds/linux/commit/887554ab96588de2917b6c8c73e552da082e5368)

<a id="e13"></a>

### E13　qla2xxx 后台线程跑在 SCSI 主机注册之前

2010-01-05 · Greg Kroah-Hartman · [SCSI: qla2xxx: dpc thread can execute before scsi host has been added](https://lore.kernel.org/all/1262651630-7354-2-git-send-email-gregkh@suse.de/)

- **现场**　主机指针存在，内部的 `shost_data` 却为零。`ps` 显示 DPC 线程已运行，配套的 FC 工作线程尚未出现。注册线程的栈还停在 sysfs 相关操作中。
- **检查**　`dis`、`ps`、`bt`、`Scsi_Host.shost_data`。
- **主线修复**　驱动初始化存在先后顺序问题。修复约束 DPC 的启动时机，让它只在主机注册就绪后使用这些字段。 [主线提交 `1486400f7edd`](https://github.com/torvalds/linux/commit/1486400f7edd009d49550da968d5744e246dc7f8)

<a id="e14"></a>

### E14　qla2xxx 端口搜索失败后仍安排会话删除

2018-07-23 · Greg Kroah-Hartman · [scsi: qla2xxx: Fix NULL pointer dereference for fcport search](https://lore.kernel.org/all/20180723122446.537509875@linuxfoundation.org/)

- **现场**　转储里首个可识别的异常 RIP 是 `qlt_schedule_sess_for_deletion+15`，后面还有工具标为可疑的异常帧。补丁所改的调用点使用刚查找的 `conflict_fcport`。
- **检查**　`bt`、异常帧。
- **主线修复**　查找可能没有结果。修复只在找到冲突端口时安排删除和读取端口名。排查时应把工具标为可疑的帧与已核实的故障指令分开。 [主线提交 `36eb8ff672fa`](https://github.com/torvalds/linux/commit/36eb8ff672faee83ccce60c191f0fef07c6adce6)

<a id="e15"></a>

### E15　irdma 卸载时工作线程卡进自旋锁

2023-12-05 · Jason Gunthorpe · [RDMA/irdma: Avoid free the non-cqp_request scratch](https://lore.kernel.org/all/20231205000632.GA2771679@nvidia.com/)

- **现场**　NMI 帧下方是自旋锁慢路径，再往下依次可见待处理请求清理、硬件反初始化和设备移除。异常对象来自初始化期间尚未完成的控制队列项。
- **检查**　`bt 3669`。
- **主线修复**　建第一个事件队列时，暂存字段里装的是控制队列对象，移除时却把它当作一般请求释放。主线区分两类对象，避免按错误布局访问锁。 [主线提交 `e3e82fcb79ee`](https://github.com/torvalds/linux/commit/e3e82fcb79eeb3f1a88a89f676831773caff514a)

[返回 E 组索引](#table-e) · [全部症状](#index)

<a id="e16"></a>

### E16　隧道发送路径的 MTU 回调为空

2019-03-06 · David Miller · [iptunnel: NULL pointer deref for ip_md_tunnel_xmit](https://lore.kernel.org/all/20190306.104502.2062582455043395783.davem@davemloft.net/)

- **现场**　按 `skb → dst → ops` 追查，前两级指针都非空，最终却得到 `mtu = 0`。输入回调为 `dst_md_discard`，说明这是元数据目的项。
- **检查**　`struct sk_buff`、`dst_entry.ops`、`dst_ops.mtu`。
- **主线修复**　普通路由和元数据项的可用操作不同。主线改用能排除元数据项的 `skb_valid_dst()`，作者报告此前稳定触发的隧道测试通过。 [主线提交 `f4b3ec4e6aa1`](https://github.com/torvalds/linux/commit/f4b3ec4e6aa1a2ca437905a519ae08e8cf6af754)

<a id="e17"></a>

### E17　HTB 与 fq_codel 组合在重置时崩溃

2015-09-22 · Kamal Mostafa · [fq_codel: explicitly reset flows in ->reset()](https://lore.kernel.org/all/1442944358-1248-88-git-send-email-kamal@canonical.com/)

- **现场**　异常 RIP 在 `htb_qlen_notify+24`，向下查栈却能看到 fq_codel 的出队与重置路径。触发条件是清空排队数据包时仍执行正常出队通知。
- **检查**　`bt`。
- **主线修复**　重置无需通过普通出队逐个清理。修复直接重置各流的排队状态，同时保留配置与统计。 [主线提交 `3d0e0af40672`](https://github.com/torvalds/linux/commit/3d0e0af40672a0bf16ca0f0591165535138c1f30)

<a id="e18"></a>

### E18　读取 vmwgfx 调试文件时解引用空管理器

2024-03-13 · Zack Rusin · [vmwgfx: Create debugfs ttm_resource_manager entry only if needed](https://lore.kernel.org/all/CABQX2QN729DjtdOzAS9jeEP_xHXT4zNaOcP59pa-KyXnME=xaw@mail.gmail.com/)

- **现场**　异常点在 `ttm_resource_manager_debug+0x11`。对应的 `mob_ttm` 调试文件存在，但设备没有分配相应的资源管理器。
- **检查**　`bt`。
- **主线修复**　检查创建入口和底层对象之间的关系。主线仅在对应管理器已分配时才建立相关调试文件。 [主线提交 `4be9075fec0a`](https://github.com/torvalds/linux/commit/4be9075fec0a639384ed19975634b662bfab938f)

<a id="e19"></a>

### E19　休眠过程中一次 DRM 警告变成二次异常

2017-07-11 · Mike Galbraith · [suspend to ram -> BOOM: exception RIP: drm_calc_vbltimestamp_from_scanoutpos+335](https://lore.kernel.org/all/1499794333.5315.8.camel@gmx.de/T/)

- **现场**　转储里有两层异常。一层在 DRM 的 `WARN_ON_ONCE`，另一层在 `report_bug+93`，对应给 `bug->flags` 写入 `BUGFLAG_DONE`。
- **检查**　`bt`、源码行定位。
- **主线修复**　模块的 `__bug_table` 被映射成只读，记录“已经警告过”时又出错。修复使模块里的表可写，解决了报告警告时的二次异常。原始 DRM 警告仍要另查。 [主线提交 `325cdacd03c1`](https://github.com/torvalds/linux/commit/325cdacd03c12629aa5f9ee2ace49b1f3dc184a8)

<a id="e20"></a>

### E20　s390x 日志打印时控制台指针指向了代码段

2021-01-22 · John Ogness · [printk: fix buffer overflow potential for print_text()](https://lore.kernel.org/all/87v9bomtd0.fsf@jogness.linutronix.de/)

- **现场**　故障后控制台不可用。`sym` 把 `console_drivers` 中的可疑地址解析为 `iomap_finish_ioend+192`，而栈顶在 `console_unlock`。这提示要查谁覆盖了指针。
- **检查**　`print`、`sym`、`bt`。
- **主线修复**　后续修复指出，格式化日志时从错误的基址写字符串终止符，导致一个零字节落到缓冲区外。补丁改用正确基址。符号落在文件系统代码内并不说明文件系统写坏了它。 [主线提交 `08d60e599954`](https://github.com/torvalds/linux/commit/08d60e5999540110576e7c1346d486220751b7f9)

[返回 E 组索引](#table-e) · [全部症状](#index)

<a id="e21"></a>

### E21　strace 跟踪多线程程序执行 exec 时卡死

2016-09-22 · Mike Galbraith · [strace lockup when tracing exec in go](https://lore.kernel.org/all/1474517702.4851.21.camel@gmail.com/) · [完整讨论](https://lore.kernel.org/lkml/20160921152946.GA24210@dhcp22.suse.cz/T/)

- **现场**　三份栈分别显示跟踪者在 `mm_access` 等锁、执行新程序的线程在 `flush_old_exec` 等同组线程退出、另一线程在 `do_exit` 尚未完成退出。
- **检查**　`bt 5138`、`bt 5140`、`bt 5141`。
- **同类修复**　跟踪者不能继续处理退出事件，执行方又在等待退出完成。后来主线针对同类死锁改让 `mm_access` 使用 `exec_update_mutex`。该提交使用另一套复现程序，不能代替原机复测。 [同类修复 `3e74fabd3971`](https://github.com/torvalds/linux/commit/3e74fabd39710ee29fa25618d2c2b40cfa7d76c7)

<a id="e22"></a>

### E22　x86 移除设备后中断描述符仍留在 CPU 向量表

2015-11-24 · Joe Lawrence · [irq_desc use-after-free in smp_irq_move_cleanup_interrupt](https://lore.kernel.org/all/5653B688.4050809@stratus.com/) · [完整讨论](https://lore.kernel.org/all/5653B688.4050809@stratus.com/T/)

- **现场**　`bt` 定位到中断清理时取锁，`kmem` 显示旧描述符已空闲。全局 IRQ 树中查到的对象与 CPU 1 的 `vector_irq[145]` 不一致，后者仍指向旧对象。逐 CPU 核对还用了作者的辅助脚本。
- **检查**　`bt`、`kmem`、`rd`、`tree`。
- **主线修复**　讨论将问题缩小到向量分配和清理并发。主线保存原 CPU 掩码，在向量锁保护下更新迁移与清理状态。报告者 Joe Lawrence 也参与了测试。 [主线提交 `41c7518a5d14`](https://github.com/torvalds/linux/commit/41c7518a5d14543fa4aa1b5b9994ac26b38c0406)

<a id="e23"></a>

### E23　只读 OverlayFS 编码根目录句柄时走错层

2024-06-13 · Youzhong Yang · [crash inside ovl_encode_real_fh() due to NULL dentry pointer](https://lore.kernel.org/all/CADpNCvaBimi+zCYfRJHvCOhMih8OU0rmZkwLuh24MKKroRuT8Q@mail.gmail.com/) · [完整讨论](https://lore.kernel.org/all/CADpNCvaBimi+zCYfRJHvCOhMih8OU0rmZkwLuh24MKKroRuT8Q@mail.gmail.com/T/)

- **现场**　6.6 和 6.8 都复现。转储里 `ovl_dentry_to_fid` 调用 `ovl_encode_real_fh+48` 时选了上层目录项，而挂载根本没有上层。
- **检查**　`bt`。
- **主线修复**　修复优先判断是否存在 upper 层，不存在时直接选择 lower 层。报告者在 2024-06-13 回信确认有效，主线提交也记录了复测。 [主线提交 `004b8d1491b4`](https://github.com/torvalds/linux/commit/004b8d1491b4bcbb7da1a3206d1e7e66822d47c6)

<a id="e24"></a>

### E24　AF_PACKET 接收环已释放，定时器仍访问旧页

2017-07-22 · liujian (CE) · [af_packet: use after free in prb_retire_rx_blk_timer_expired](https://lore.kernel.org/all/4F88C5DDA1E80143B232E89585ACE27D018C33F1@DGGEMA502-MBX.china.huawei.com/) · [完整讨论](https://lore.kernel.org/all/4F88C5DDA1E80143B232E89585ACE27D018C33F1@DGGEMA502-MBX.china.huawei.com/T/)

- **现场**　vmcore 里当前块指针含连续的 `0x6b`，接收环的 `pg_vec` 已为零。故障发生在回收块的定时器中，讨论还对照了定时器仍处于活动状态的警告。
- **检查**　`struct pgv`、异常 RIP。
- **主线修复**　接收环可以在套接字尚未关闭时被移除。主线把定时器停止条件与旧接收环的实际释放关联起来。报告者在讨论末尾回复，补丁后未再遇到。 [主线提交 `c800aaf8d869`](https://github.com/torvalds/linux/commit/c800aaf8d869f2b9b47b10c5c312fe19f0a94042)

<a id="e25"></a>

### E25　网状网络重组分片时 skb 尾部越界

2014-11-18 · Philipp Psurek · [B.A.T.M.A.N. kernel BUG at net/core/skbuff.c:100](https://lore.kernel.org/all/1416347918.9920.10.camel@gmail.com/T/) · [后续回信](https://lore.kernel.org/all/547B0D0D.200@hundeboll.net/)

- **现场**　多份 vmcore 中反复出现 `skb_put ← batadv_frag_skb_buffer ← batadv_recv_frag_packet`。日志还给出了本次追加的长度。部分异常帧虽被标为可疑，日志与稳定栈段仍指向同一路径。
- **检查**　`log`、`bt`。
- **主线修复**　主线说明，最后收到的分片和队首用于输出的分片可能不同。用前者的长度估算后者的剩余空间会少分配尾部。修复用实际输出对象计算扩容大小。 [主线提交 `5b6698b0e4a3`](https://github.com/torvalds/linux/commit/5b6698b0e4a37053de35cc24ee695b98a7eb712b)

[返回 E 组索引](#table-e) · [全部症状](#index)

<a id="e26"></a>

### E26　XFS 缓冲区页数为 16，页数组却为空

2024-05-01 · Darrick J. Wong · [xfs: fix system crash caused by null bp->b_pages](https://lore.kernel.org/all/20240501225942.GN360919@frogsfrogsfrogs/) · [完整讨论](https://lore.kernel.org/all/20240501225942.GN360919@frogsfrogsfrogs/T/)

- **现场**　vmcore 显示 `b_page_count = 16`、`b_pages = NULL`。最初的补丁拟在验证 inode 缓冲区时判空。维护者追问内核版本，并指出缓冲区指针本身可能已经失效。
- **检查**　`struct xfs_buf`。
- **回溯已有修复**　报告者随后找到了已有修复。重试写入前若先清失败标记，可能丢失最后一个引用。先放入延迟写队列取得引用再清标记，报告者合入相关改动后未再复现。 [原帖回溯的提交 `d43aaf1685aa`](https://github.com/torvalds/linux/commit/d43aaf1685aa471f0593685c9f54d53e3af3cf3f)

[返回 E 组索引](#table-e) · [全部症状](#index)

## F　复测、回退与仍有争议的判断（18）

优先看后续回复如何改变最初判断。标注的状态仅限所链材料。

<a id="f1"></a>

### F1　GRE 链路抖动时在 ICMP 错误处理路径 panic

2013-05-21 · Daniel Petre · [ip_gre: fix kernel panic with icmp_dest_unreach](https://lore.kernel.org/all/D2CA09D3-A93C-48CF-A23B-DC1B76D66818__20552.8705650524$1369162436$gmane$org@rcs-rds.ro/T/) · [同主题原始讨论](https://lore.kernel.org/lkml/D2CA09D3-A93C-48CF-A23B-DC1B76D66818@rcs-rds.ro/T/)

- **现场**　多份 vmcore 都经过 `ipgre_tunnel_xmit → icmp_send`。临时绕开 ICMP 发送后症状消失，说明路径相关，却不能据此删除正常的错误通知。
- **检查**　`bt`、`log`。
- **试验通过**　Eric Dumazet 提议把包控制区中 IP 选项的初始化移到更早的位置。报告者应用后反复切换链路，未再观察到 panic。

<a id="f2"></a>

### F2　长时间运行后，CPU 时间统计出现除法异常

2012-03-16 · Fawzi Mohamed · [fix oops in updating thread cputime and task time](https://lore.kernel.org/all/A4012A3B-7FF6-4ED8-8E00-51661D11CF4C@gmx.ch/T/)

- **现场**　vmcore 显示系统运行约 19 天，任务状态带 PANIC。`bt` 只保留有限的寄存器上下文，作者再对照时间统计中的整数除法和另一次同类报告。
- **检查**　`bt`、转储概要。
- **试验通过**　作者用 64 位除法替代会截断除数的操作，报告连续计算超过 35 天未再复现。评审指出乘法也可能溢出，且 19 天的触发时间仍需解释。

<a id="f3"></a>

### F3　auditd 自己等审计队列腾出空间

2013-10-11 · Toshiyuki Okajima · [audit: hang up in audit_log_start executed on auditd](https://lore.kernel.org/all/5257EF15.6080209@jp.fujitsu.com/) · [完整讨论](https://lore.kernel.org/all/5257EF15.6080209@jp.fujitsu.com/T/)

- **现场**　KVM 内取得的转储显示 auditd 卡在 `audit_log_start` 的超时等待里。积压队列需要 auditd 消费，但消费方自己也被流量控制阻挡。
- **检查**　`bt 1426`。
- **试验通过**　讨论中测试了缩小 `audit_cmd_mutex` 持锁范围的改动。报告者回信确认原复现程序不再卡住，并给出 Tested-by。其他配置竞争仍需分开看。

<a id="f4"></a>

### F4　NVMe/TCP 发送失败，重试时请求已经空闲

2025-02-10 · zhang.guanghui · [nvme-tcp: fix a possible UAF when failing to send request](https://lore.kernel.org/all/2025021015413817916143@cestc.cn/) · [完整讨论](https://lore.kernel.org/all/2025021015413817916143@cestc.cn/T/)

- **现场**　转储里传输层还显示 `NVME_TCP_SEND_DATA`，块层请求却是 `MQ_RQ_IDLE`，且 `mq_hctx = NULL`。作者怀疑接收完成与发送失败处理同时处置了该请求。
- **检查**　`struct nvme_tcp_request`、`struct request`。
- **有限复测**　讨论转向发送失败后由错误恢复路径统一清理。复测期间没有再次出现发送失败，不能证明补丁已经覆盖故障分支。

<a id="f5"></a>

### F5　SRP 回收命令时主机资源已失效

2022-07-01 · Li, Zhijian · [scsi: core: Call blk_mq_free_tag_set() earlier](https://lore.kernel.org/all/ea467e1c-dc50-a0cd-2714-22551ec327b1@fujitsu.com/)

- **现场**　从 `srp_target_port` 追到 `srp_host`、`srp_device`，发现 `srp_device.dev` 为零。加日志后的构建中，`srp_exit_cmd_priv+0x6c` 对应读取 `target->srp_host->srp_dev`，下一行才访问 `dev->dev`。字段为零这一观察不能单独证明哪次访问触发了故障。
- **检查**　`struct srp_device`、`dis -s`。
- **补丁回退**　[原提交](https://github.com/torvalds/linux/commit/f323896fe6fa8fa55ed37cb8b804fa97ead641c3)提前释放标签集，使退出回调更早运行。由于移除主机的调用方持有引用时可能死锁，该系列后来被回退。不能把原提交当作最终修复。 [回退提交 `2b36209ca818`](https://github.com/torvalds/linux/commit/2b36209ca8182c5e0221dd416106d434de433d34)

[返回 F 组索引](#table-f) · [全部症状](#index)

<a id="f6"></a>

### F6　同机 NFS 客户端与服务端导致系统任务阻塞

2024-12-03 · Li Lingfeng via Bugspray Bot · [deploying both NFS client and server on the same machine triggle hungtask](https://lore.kernel.org/all/20241203-b219550c0-abf5589a5df5@bugzilla.kernel.org/T/)

- **现场**　5.10 的 vmcore 中，`nfsd_mutex` 与 `shrinker_rwsem` 分别关联 PID 234577 和 234291。后者的栈经过 `nfs4_evict_inode`，使文件系统等待牵连到全局回收。
- **检查**　`p`、`task_struct.pid`、`bt`。
- **待复测**　评审提醒，最先看到的 `nfsd_mutex` 可能只是次要现象。Neil Brown 指出 6.7 的全局收缩器锁改动可能消除跨文件系统阻塞，建议复测。未见原环境确认。 [回复提到的提交 `ca1d36b82394`](https://github.com/torvalds/linux/commit/ca1d36b823944f24b5755311e95883fb5fdb807b)

<a id="f7"></a>

### F7　NVMe/TCP 重连在地址 0x230 处崩溃

2021-06-01 · Engel, Amit · [nvme_tcp BUG: unable to handle kernel NULL pointer dereference at 0000000000000230](https://lore.kernel.org/all/CO1PR19MB48850A829FEF374C7FC156EFEE3E9@CO1PR19MB4885.namprd19.prod.outlook.com/T/)

- **现场**　RHEL 8.3 的 vmcore 显示崩溃在 `_raw_write_lock_bh`。`struct sock -o` 显示锁偏移为 560，即 `0x230`，与故障地址吻合。
- **检查**　`bt -l`、`struct sock -o`。
- **修正判断**　报告者最初怀疑 `queue->sock`，随后改为 `sock->sk` 为空。讨论核对了发行版缺少的停队列互斥保护，以及启动失败分支。未见最终复测。

<a id="f8"></a>

### F8　NVMe 多路径切换时父子 bio 的生命周期不同

2023-03-21 · Lei Lei2 Yin · [nvme: fix heap-use-after-free and oops in bio_endio for nvme multipath](https://lore.kernel.org/all/PS1PR03MB4939A124F814F35E69C7D59B88819@PS1PR03MB4939.apcprd03.prod.outlook.com/T/)

- **现场**　报告者在回信中打印父子 `bio`，子项的 `bi_end_io` 是 `bio_chain_endio`，`bi_private` 正好指向父项。结合释放栈，作者怀疑命名空间清理后，完成路径仍使用父项的 `bi_disk`。
- **检查**　`bt`、`p` 检查两份 `bio`。
- **版本受限**　讨论针对 5.10.y。评审指出新内核中该字段已经消失，建议先找出上游如何消除问题，再判断适合回移哪一处改动。

<a id="f9"></a>

### F9　ext4 回写线程连续多日占满一个 CPU

2021-04-10 · Wen Yang · [ext4: add a configurable parameter to prevent endless loop in ext4_mb_discard_group_p](https://lore.kernel.org/all/0e0c2283-5eb9-e121-35b2-61dbccc8203b@linux.alibaba.com/) · [完整讨论](https://lore.kernel.org/all/0e0c2283-5eb9-e121-35b2-61dbccc8203b@linux.alibaba.com/T/)

- **现场**　vmcore 中预分配链表非空。按成员偏移还原对象，发现 `pa_count = 1`、`pa_deleted = 0`、`pa_free = 22`。该预分配仍在使用，当前循环无法回收。
- **检查**　`list`、`struct -xo`、`rd`。
- **定位到循环**　这解释了链表未空而重试又没有进展的现象。讨论继续追查引用为什么长期不消失。设置重试上限只能限制影响，不能解释持有者。

<a id="f10"></a>

### F10　ARM64 换入页面时请求留在任务的 plug 中

2021-04-04 · Stillinux · [mm/swap: fix system stuck due to infinite loop](https://lore.kernel.org/all/CAKN5gCgh31rhvnoVSXVrOzony+KcRrY0UwzdgT1WZq84pD2EnA@mail.gmail.com/) · [完整讨论](https://lore.kernel.org/all/CAKN5gCgh31rhvnoVSXVrOzony+KcRrY0UwzdgT1WZq84pD2EnA@mail.gmail.com/T/)

- **现场**　系统卡住后，作者从 vmcore 中定位到任务 938，发现 `blk_plug.rq_count = 1`，又用请求开始时间核对持续时长。其他任务在等 I/O。
- **检查**　`ps -S`、`task`、`struct blk_plug`。
- **待验证**　作者推测 `swapcache_prepare()` 反复返回 `-EEXIST`，导致暂存请求无法发出。评审追问为何会持续返回该值，以及更换分配标志为什么能修复它。

[返回 F 组索引](#table-f) · [全部症状](#index)

<a id="f11"></a>

### F11　实时内核软锁死，停止其他 CPU 的线程在等谁

2024-06-18 · Derek Barbosa · [printk/nbcon.c: watchdog BUG: softlockup - CPU#x stuck for 78s](https://lore.kernel.org/all/ZnHF5j1DUDjN1kkq@debarbos-thinkpadt14sgen2i.remote.csb/) · [完整讨论](https://lore.kernel.org/all/ZnHF5j1DUDjN1kkq@debarbos-thinkpadt14sgen2i.remote.csb/T/)

- **现场**　把掩码 `0x8000000` 解成 CPU 27，再对照 `multi_stop_data.active_cpus`。CPU 27 的栈位于 `nbcon_reacquire` 和控制台输出路径。
- **检查**　`struct cpumask`、`eval -b`、`bt -c 27`。
- **定位到 CPU**　这把调查从等待方移到应当推进的 CPU。后续讨论涉及长时间输出、调度机会和 watchdog 更新位置。单次现场仍不足以证明函数永远不会返回。

<a id="f12"></a>

### F12　实时调度选择任务时只找到优先级哨兵

2024-10-29 · Jon Kohler · [BUG_ON in Kernel 5.10.205 pick_next_rt_entity kernel/sched/rt.c:1616](https://lore.kernel.org/all/39C96BD2-7DED-4E31-BDCF-D81863D37827@nutanix.com/) · [完整讨论](https://lore.kernel.org/all/39C96BD2-7DED-4E31-BDCF-D81863D37827@nutanix.com/T/)

- **现场**　5.10.205 的报告中，`rt_nr_running = 0`，优先级位图为 `{0, 68719476736}`。第二个 64 位字的第 36 位对应总索引 100，正是哨兵位置。
- **检查**　`runq`、`struct rt_rq`、`bt`。
- **状态矛盾**　这解释了为什么查找返回 `idx >= MAX_RT_PRIO` 并触发断言。真正要解释的是为什么空队列仍进入选择路径，原帖没有给出已验证的修复。

<a id="f13"></a>

### F13　IPMI 硬锁死时，哪次访问触发了 BMC 查询

2025-08-07 · Corey Minyard · [ipmi_si: watchdog: Watchdog detected hard LOCKUP](https://lore.kernel.org/all/aJUMlAG17c6lCgFq@mail.minyard.net/) · [完整讨论](https://lore.kernel.org/all/aJUMlAG17c6lCgFq@mail.minyard.net/T/)

- **现场**　从同一任务的栈和打开文件确认正在读固件修订属性，路径进入 `__bmc_get_device_id`。日志同一时段出现多条 KCS 状态异常和设备 ID 查询失败。
- **检查**　`bt -l`、`files`、`log -c`。
- **定位到操作**　维护者认为 BMC 重置期间查询可能一直等到超时。讨论了限制访问与日志速率，但尚不能从这些证据断言限速能消除硬锁死。

<a id="f14"></a>

### F14　bcache 唤醒等待者时指针可能已经失效

2020-11-25 · Marc Smith · [closures: fix a race on wakeup from closure_sync](https://lore.kernel.org/all/CAH6h+heN_CVDiWDFBfE1utsk8B7u4hUTwD-kQwTy8SUawvRw+A@mail.gmail.com/)

- **现场**　在 5.4.69 上，`dis closure_sync_fn` 显示先写 `done = 1`，再读取任务指针。等待方一旦看到完成标志，就可能先行返回。
- **检查**　`bt`、`dis`。
- **区分两种竞态**　原补丁通过 RCU 保护任务生命周期。回信另指出编译后读写顺序问题，比较了不同构建并试验显式单次读写。不能把前一个补丁视为已经验证后一种情形。 [原始 RCU 修复 `a22a9602b88f`](https://github.com/torvalds/linux/commit/a22a9602b88fabf10847f238ff81fde5f906fef7)

<a id="f15"></a>

### F15　mlx5 子接口尚未打开完毕就开始收包

2026-12-03 · Etienne AUJAMES · [net/mlx5e: preallocate child PKEY channel_stats at init](https://lore.kernel.org/all/axEqaGn--mwLclsc@eaujamesFR0130/) · [完整讨论](https://lore.kernel.org/all/axEqaGn--mwLclsc@eaujamesFR0130/T/)

- **现场**　MOFED 24.10 现场中，一份栈在父接口 NAPI 的接收路径，另一份还在执行 `mlx5i_pkey_open`。父接口已能把包交给子接口，后者的统计项尚未就绪。
- **检查**　`bt -s`、`bt -s 4970`。
- **方案演变**　最初建议预分配统计项，后续版本改为等通道打开并激活后再添加接收规则。评审认可新方向，同时要求重新整理补丁系列。

[返回 F 组索引](#table-f) · [全部症状](#index)

<a id="f16"></a>

### F16　TCMU 重置环形缓冲区时向空基址写入

2018-07-19 · Xiubo Li · [tcmu: fix crash for dereferencing the released udev->mb_addr memory](https://lore.kernel.org/all/1532010659-4657-1-git-send-email-xiubli@redhat.com/) · [完整讨论](https://lore.kernel.org/all/1532010659-4657-1-git-send-email-xiubli@redhat.com/T/)

- **现场**　异常处 `R14 = 0`，故障指令向 `R14 + 0x40` 写零。可以确认使用了空基址，但这不说明缓冲区此前一定存在。
- **检查**　`bt`、`dis`。
- **区分两种时序**　作者最初怀疑 `mb_addr` 已被释放，评审提出配置尚未完成也能得到相同结果。主线另有配置检查，防止设备就绪前执行重置，不能由此推定所有样本均为同一根因。 [配置检查 `a30b0473b626`](https://github.com/torvalds/linux/commit/a30b0473b62652f9b8ccb1e4f4a3a3c31d2b72b3)

<a id="f17"></a>

### F17　XFS 设备掉线后卸载一直等待

2023-03-09 · Long Li · [xfs: fix hung when transaction commit fail in xfs_inactive_ifree](https://lore.kernel.org/all/20230309141030.GA2546427@ceph-admin/)

- **现场**　先出现日志 I/O 错误，再见 `xfs_inactive_ifree` 提交事务返回 `-5`。卸载任务睡在 `xfs_ail_push_all_sync`，上层是刷新 inode 与卸载文件系统。
- **检查**　`dmesg`、`bt 3368`。
- **定位到等待点**　评审追问事务失败时哪些日志项仍留在活动项列表 AIL，以及由谁中止或移除。邮件提供了排查路径，不能据此断言任意 AIL 等待都需要相同补丁。

<a id="f18"></a>

### F18　TCP 查找已建立连接时反复遍历错误的桶

2023-03-14 · mingkun bian · [Soft lockup in __inet_lookup_established()](https://lore.kernel.org/all/CAL87dS1ZCNaX6F+NGNm=RTFNJ0pE7zfceX2YCJc_N-K8cMPefQ@mail.gmail.com/) · [完整讨论](https://lore.kernel.org/all/CAL87dS1ZCNaX6F+NGNm=RTFNJ0pE7zfceX2YCJc_N-K8cMPefQ@mail.gmail.com/T/)

- **现场**　作者对照多份 4.18 系列 vmcore。一个样本中，按报文哈希找到的桶号是 `0x13242`，链尾标记解出的桶号却是 `0x277df`，两处桶头指向同一个链表节点。
- **检查**　`p` 检查哈希桶和套接字。
- **版本受限**　这一差异能解释查找为何反复重试。作者怀疑 TIME_WAIT 套接字复用，但评审要求先核对供应商内核及已回移修复，未确认唯一触发原因。

[返回 F 组索引](#table-f) · [全部症状](#index)

## G　从转储还原现场的讨论（20）

本组各例均明确使用了转储。G1 至 G5 包含补丁或更新反馈，G9 是受控实验，其余案例可按证据和进展筛选。

<a id="g1"></a>

### G1　5.17 起卸载 resctrl 时出现低地址缺页

2022-03-21 · Jirka Hladky · [PANIC: "Oops: 0000 \[#1\] PREEMPT SMP PTI" starting from 5.17 on dual socket Intel Xeon Gold servers](https://lore.kernel.org/all/CAE4VaGDZr_4wzRn2___eDYRtmdPaGGJdzu_LCSkJYuY9BEO3cw@mail.gmail.com/T/)

- **现场**　双路 Xeon 上跑基准测试后 Oops。`bt` 的异常 RIP 为 `kernfs_remove+7`，对照调用者发现 resctrl 把 `kn_info` 交给了它。另一份日志给出的故障地址是 `0x8`。
- **检查**　`sys`、`bt`。
- **报告者确认**　切换到按文件系统加锁以后，函数为了找到锁先访问节点，破坏了原来允许传入 NULL 的行为。补丁在取锁之前先检查节点。报告者确认修复了现场问题，串末仍有人追问正式投稿。

<a id="g2"></a>

### G2　启用 IBPB 后，创建任务时硬锁死

2018-01-20 · Hou Tao · [ibpb_enabled = 1 leads to hard LOCKUP under x86_64 host machine](https://lore.kernel.org/all/12e55119-4f5b-da63-2b1c-14fb70243b21@huawei.com/T/)

- **现场**　报告者从多份 kdump 中挑出 CPU 57，对照运行队列和当前任务栈。越过停机用的 NMI 帧，原始现场落在新任务唤醒路径取自旋锁处。
- **检查**　`runq -m -c 57`、`bt 8173`。
- **厂商回复**　回复指出这是该系列厂商内核合入缓解补丁时的实现问题，已随后续更新修复。不能据此把所有启用 IBPB 的系统归为同一故障。

<a id="g3"></a>

### G3　32 位 x86 上 XFS 格式化日志项触发断言

2014-01-26 · Michael L. Semon · [merge window blues, XFS broken](https://lore.kernel.org/all/52E56386.5040802@gmail.com/T/)

- **现场**　转储中 `assfail` 的调用者是 `xfs_buf_item_format`。参与者又检查了 inode 日志项的反汇编，追查日志缓冲区的起始地址是否按 8 字节对齐。
- **检查**　`bt`、`gdb disass /m`。
- **补丁复测**　在 32 位平台，含指针的结构可能只保证 4 字节对齐。讨论给出的补丁将初始数据区按 8 字节对齐。报告者反馈补丁持续有效，维护者说明已进入 XFS 修复分支。

<a id="g4"></a>

### G4　ARM64 压缩写入时 Btrfs 工作线程 Oops

2021-10-12 · Chris Murphy · [5.14.9 aarch64 OOPS Workqueue: btrfs-delalloc btrfs_work_helper](https://lore.kernel.org/all/9e746c1c-85e5-c766-26fa-a4d83f1bfd34@suse.com/T/)

- **现场**　拿到 vmcore 后，开发者看到 `inode = 0`，但 `locked_page` 仍有值，区间为 0 至 4095。异步工作对象还保留启动、提交和释放三个回调。
- **检查**　`struct async_chunk`。
- **数日复测**　讨论转向异步阶段间的内存可见性。加入屏障后，另一名测试者连续几日未复现。崩溃后文件系统无法挂载是另外报告的现象，回信仍在索要证据。

<a id="g5"></a>

### G5　dm-thin 销毁工作队列后仍有延迟任务入队

2015-12-09 · Nikolay Borisov · [corruption causing crash in __queue_work](https://lore.kernel.org/all/566E80AE.7020502@kyup.com/T/)

- **现场**　先读取工作队列的标志和 NUMA 指针表，再检查延迟任务。看似没有初始化的表，也可能属于已销毁的工作队列。
- **检查**　`struct workqueue_struct`、`rd`、`struct delayed_work`。
- **24 小时复测**　试验补丁在挂起路径同步取消 `waker` 和 `no_space_timeout`，再排空工作队列。此前常有多台机器崩溃，改动后观察 24 小时未再发生。讨论解释了回调再次排队的时间窗口。

[返回 G 组索引](#table-g) · [全部症状](#index)

<a id="g6"></a>

### G6　XFS 卸载时，同一挂载点仍有后台同步

2012-03-23 · Ben Myers · [BUG in xlog_get_lowest_lsn](https://lore.kernel.org/all/20120514203449.GE16099@sgi.com/T/)

- **现场**　一条栈在卸载，另一条栈在推送日志。作者结合反汇编和保存在栈上的寄存器还原 `xfs_mount`，确认卸载任务与崩溃任务指向同一个文件系统。
- **检查**　`bt -f`、`dis`、`xfs_trans_t`。
- **补丁讨论**　由此可以具体检查卸载与后台同步之间的互斥。初版建议让同步线程使用 `s_umount`，后续讨论还涉及停止工作线程的时机。不要把初版当成最终实现。

<a id="g7"></a>

### G7　Intel X722 加载 XDP 程序立即 panic

2020-08-07 · Rafael Vargas · [Kernel Panic when loading XDP on i40e driver](https://lore.kernel.org/all/CAEaYoca34NU43BK9VQdpM5W-j4uHSix4VW=G9Ja8iNRVZ5Zsjg@mail.gmail.com/T/)

- **现场**　三台使用 i40e 的机器出现类似故障。第三台的 kdump 将问题缩小到安装 XDP 程序的队列循环，驱动在该处逐项更新 `rx_rings[i]`。
- **检查**　`bt`。
- **驱动方确认**　驱动开发者确认已知 X722 上的问题，表示正在准备补丁。这串邮件没有给出原设备应用正式补丁后的结果。

<a id="g8"></a>

### G8　NetXen 接收路径可能重复处理同一缓冲区

2013-12-17 · David Gibson · [netxen: bug fix and diagnostics for possible (hardware?) bug](https://lore.kernel.org/all/20140124064411.GC4361@voom.redhat.com/T/)

- **现场**　生产机的转储栈经过 `netxen_nic_poll` 和 `netxen_process_rcv_ring`。作者据缓冲区状态推演，若返回的索引依次是 X、Y、X，同一缓冲区会在一次处理过程中被重复使用。
- **检查**　`bt`。
- **防御性补丁**　补丁加入接收缓冲区索引和句柄的一致性检查。串中仍在讨论开销及硬件是否返回错误索引，硬件故障尚未坐实。

<a id="g9"></a>

### G9　NFSv4 服务端重启后误报锁恢复失败

2018-11-30 · Scott Mayhew · [NFSv4: fix "Lock reclaim failed" false positives](https://lore.kernel.org/all/20181130144403.31621-1-smayhew@redhat.com/T/)

- **现场**　测试可完成，抓包也未见失败。作者在测试环境专门取得两份转储，将 `nfs4_state.lock_states` 与 inode 上的 POSIX 文件锁逐个对照，发现恢复开始时还有线程正在获取锁。
- **检查**　`log`、`px`、`list -H`、`inode.i_flctx`。
- **受控取证**　锁状态对象可能比实际文件锁存活更久。补丁建议只对确实尝试过恢复、却未完成初始化的锁发出告警。这是诊断误报的实验样本。

<a id="g10"></a>

### G10　Btrfs 与 NFS 高负载下 CPU 停滞，主机最终挂起

2021-07-05 · Timothy Pearson · [CPU stall, eventual host hang with BTRFS + NFS under heavy load](https://lore.kernel.org/all/34A4C7EB-2798-4482-A786-90161F5F9E34@oracle.com/T/)

- **现场**　转储里 RPC 任务的 `tk_status` 为零，运行状态同时含已收到信号、活动、排队与运行等标记。另一个工作线程正沿 NFS 回调更新路径关闭 RPC 客户端。
- **检查**　`set`、`bt`、`rpc_task.tk_runstate`。
- **交叉核对**　两份栈把检查范围缩小到终止请求和重新调度之间的交互。后续还对照补丁、跟踪事件与抓包，不能仅凭标题将挂起归因于 Btrfs。

[返回 G 组索引](#table-g) · [全部症状](#index)

<a id="g11"></a>

### G11　tmpfs 遍历目录 A，却读到了目录 B 的内容

2019-09-03 · zhengbin (A) · [Possible FS race condition between iterate_dir and d_alloc_parallel](https://lore.kernel.org/all/afdfa1f4-c954-486b-1eb2-efea6fcc2e65@huawei.com/T/)

- **现场**　目录 A 有 177 个文件，B 有 25 个。访问 A 时 `ctx.pos = 27`，恰好等于两个特殊目录项加上 B 的文件数。走到 B 的链表头时，遍历代码仍在拿 A 的表头判断结束。
- **检查**　`bt`、`struct dir_context`。
- **还原遍历位置**　这个数字解释了为什么循环没有及时停止。串中进一步讨论并行查找与目录遍历的同步，报告者最初怀疑的提交仍需独立验证。

<a id="g12"></a>

### G12　PowerPC 路径查找时目录项名称指针为零

2016-07-14 · Feifei Xu · [fs/dcache.c: NULL pointer dereference on dentry_string_cmp](https://lore.kernel.org/all/83724554-69c8-2b87-8e43-7ad252ec18c8@linux.vnet.ibm.com/T/)

- **现场**　把 `__d_lookup_rcu+0x150` 映射回源码，并直接读取目录项。`d_name.name` 在转储中确实为 NULL，后续补充日志还出现了 `list_del corruption`。
- **检查**　`gdb l*`、`struct dentry`。
- **排除简单解释**　评审指出该字段在此处本应始终有效，单纯增加判空会掩盖异常状态。还要结合发行版内核及更早的链表损坏查明写坏对象的路径。

<a id="g13"></a>

### G13　Ceph RBD 顺序写入触发对象回调断言

2013-06-20 · Andreas Bluemle · [rbd: assertion failure in rbd_img_obj_callback()](https://lore.kernel.org/all/20130620104004.10574583@doppio/T/)

- **现场**　作者从回复处理函数的返回位置还原对象，发现 `img_request` 为 NULL，映像偏移仍在 1 TiB 范围内，而链表前后指针都带有删除后的毒化值。
- **检查**　`bt`、`dis`、`gdb x/20xg`。
- **定位断言**　空字段解释了断言为什么触发，毒化值进一步支持对象已被摘链的推测。仅凭这份现场尚不能确定哪个释放路径与回调发生竞争。

<a id="g14"></a>

### G14　perf 遍历同组事件时 CPU 软锁死

2023-11-29 · Zhengyuan Liu · [Question about perf sibling_list race problem](https://lore.kernel.org/all/CAOOPZo5oFZAs3sMcEgmTEZy3ef4jg630xL3mUBx3bvV6tQcdQg@mail.gmail.com/T/)

- **现场**　CPU 29 在 `perf_iterate_sb` 停滞。作者读取事件对象，又找到另一个正在销毁事件的进程，提出遍历者和删除者同时操作同一链表的时序。
- **检查**　`struct perf_event`、`bt 3284533`。
- **竞态假设**　评审要求在较新的内核上验证。现场发生频率很低，报告者没有稳定复现程序。不能仅凭另一个版本删除相关操作就判定旧内核有可直接回移的修复。

<a id="g15"></a>

### G15　无线驱动两次空指针异常落在不同模块

2015-12-20 · Rich · [Panic in rtl8192ee on 4.2 kernel (Ubuntu 15.10)](https://lore.kernel.org/all/CAOeNLup9d+HpCsXw-ke3sqoAmCCdjDz+S3APuuauK1Qra2K9ig@mail.gmail.com/T/)

- **现场**　早先日志指向 `rtl92ee_set_desc`，随后转储的异常 RIP 却是 `halbtc_get_rfreg+35`，调用链经过蓝牙共存配置和无线芯片初始化。模块的源码行也未完全解析。
- **检查**　`bt -l`。
- **区分样本**　应分别核对每次异常的模块构建和符号。两次都涉及同一无线设备，仍不足以认定两个故障点来自同一条代码路径。

[返回 G 组索引](#table-g) · [全部症状](#index)

<a id="g16"></a>

### G16　mpt3sas 关机或卸载期间提交命令崩溃

2022-07-25 · Sreekanth Reddy · [scsi: mpt3sas: fix kernel panic in scsih_qcmd after shutdown/unload](https://lore.kernel.org/all/CAK=zhgpD=+LFReApyqN3X_0LKoMOdsEivQD6ehQf4zQkFa5o_w@mail.gmail.com/)

- **现场**　原报告引用的 vmcore 显示 `remove_host = 1`，请求池和 sense 指针都为零。作者据此提出在提交命令前检查移除标记。
- **检查**　`struct MPT3SAS_ADAPTER`。
- **评审质疑**　维护者指出关机通常不会释放这些池，卸载时也应先注销目标设备，而且部分命令另有处理。需要实际驱动版本和完整异常栈才能判断时序。

<a id="g17"></a>

### G17　软件 RDMA 在释放对象时发生异常

2019-12-25 · Frank Huang · [rxe panic](https://lore.kernel.org/all/CAKC_zStGqt_BO=sos+jtfEvxO3ZEgv4Sf-YytNPowhnBtGdDog@mail.gmail.com/T/)

- **现场**　对部分转储加载驱动符号后，异常点落在 `rxe_elem_release+15`，上一层是 `rxe_responder`。讨论结合反汇编回看引用计数操作。
- **检查**　`bt`、`mod -s`、`dis -lr`。
- **待上游验证**　评审追问获取引用时是否能保证队列对对象仍然存活。已有相似修复，回信仍要求在上游内核复测，未把其中任意一条指定为本例修复。

<a id="g18"></a>

### G18　Lustre 断开 RDMA 连接时工作线程低地址缺页

2024-12-17 · xiyan · [rdma_cm: unable to handle kernel NULL pointer dereference in process_one_work when disconnect](https://lore.kernel.org/all/2024121711472494997716@cestc.cn/T/)

- **现场**　部分转储显示访问地址为 `0x8`，异常点为 `process_one_work+46`。讨论围绕断连时工作项是否已损坏展开，报告者还尝试换用 NVMe-oF 场景复现。
- **检查**　`bt`、异常 RIP。
- **厂商内核**　回信提醒原环境包括 Lustre 与 MOFED，建议由供应商继续核查。工作队列是观察到异常的位置，转储没有证明损坏源就在通用工作队列实现。

<a id="g19"></a>

### G19　lpfc 完成队列工作线程空指针异常

2024-07-08 · Jiatong Shen · [Asking for help to debug a lpfc driver panic](https://lore.kernel.org/all/CALqm=dfuV5038UezFUHZGXh9Dx9xj24_aucxnqXf6J9jGaPNCg@mail.gmail.com/T/)

- **现场**　日志给出 `lpfc_sli4_cq_get+0x23`，vmcore 中同一位置显示为 `+35`。两种进制表示同一偏移。跨过缺页处理栈，可见调用者是处理完成队列的工作项。
- **检查**　`bt`、异常 RIP。
- **定位调用者**　可从该调用点反查传入的队列对象及其生命周期。原帖只有异常现场，未证明队列为空的具体原因。

<a id="g20"></a>

### G20　ARM64 看门狗复位时 CPU 空闲，队列里仍有任务

2024-05-07 · Vijay Balakrishna · [Watchdog Reset on Idle CPU with a task on its runq](https://lore.kernel.org/all/f1d66585-64ee-4052-928a-bd5182ea4ca8@linux.microsoft.com/T/)

- **现场**　CPU 0 的当前任务是 `swapper/0`，实时队列为空，CFS 树中仍有 `rcu_sched`。报告者又对当前任务做了回溯，日志里能看到空闲路径和转储内核启动。
- **检查**　`runq -c 0`、`bt`。
- **快照边界**　这份快照能说明当时谁在运行、谁在排队。它没有给出入队持续时间，单凭此图景还不能证明该 CPU 长期漏掉唤醒。

[返回 G 组索引](#table-g) · [全部症状](#index)

<a id="lookup"></a>

## 命令速查与检索入口

| 想回答的问题 | 先查什么 | 对照阅读 |
| --- | --- | --- |
| 栈顶是 `panic` 或 `crash_kexec`，原始故障在哪？ | 从 `log` 找首个异常，再用 `bt` 区分转储、异常处理和故障现场。x86 看异常 RIP，PowerPC 对照 NIP 与 LR。 | [A1](#a1) · [B1](#b1) · [B2](#b2) |
| 一条指令访问了哪个字段？ | 用 `dis -l`、`sym` 和 `struct -o` 核对指令、符号、偏移，再对比寄存器和对象。 | [A6](#a6) · [B4](#b4) · [B5](#b5) |
| 多个任务都在等，先看谁？ | 从 `ps -m` 找长期阻塞者，用 `bt` 追到应当完成工作的线程。其他 CPU 的现场可用 `bt -c` 对照。 | [A3](#a3) · [A4](#a4) · [C4](#c4) |
| 指针非空，为什么仍然不安全？ | 查对象状态、完成回调和引用计数，核实访问时谁还持有对象。 | [B3](#b3) · [B6](#b6) · [B7](#b7) |
| 怎样判断计数或链表是否合理？ | 用 `struct`、`list` 核对相邻节点、对称操作和同一对象的不同字段。 | [B8](#b8) · [C1](#c1) · [C2](#c2) |

**继续找原始邮件。** 本次使用了 [Lore 全站检索 “crash> bt” + “vmcore” + “panic”](https://lore.kernel.org/all/?q=%22crash%3E%20bt%22%20%22vmcore%22%20%22panic%22)，也从主线提交的邮件标识回查原文。可把关键词换成 [结构体检查与死锁](https://lore.kernel.org/all/?q=%22crash%3E%20struct%22%20deadlock) 或 [反汇编与空指针](https://lore.kernel.org/all/?q=%22crash%3E%20dis%22%20%22NULL%20pointer%22)。这些是检索入口，结果会随归档更新。

**按命令继续检索**　[struct 与 vmcore](https://lore.kernel.org/all/?q=%22crash%3E%20struct%22%20%22vmcore%22) · [bt 与 crash dump](https://lore.kernel.org/all/?q=%22crash%3E%20bt%22%20%22crash%20dump%22) · [ps 与死锁](https://lore.kernel.org/all/?q=%22crash%3E%20ps%22%20%22deadlock%22) · [dis 与修复标签](https://lore.kernel.org/all/?q=%22crash%3E%20dis%22%20%22Fixes%3A%22) · [bt 与修复标签](https://lore.kernel.org/all/?q=%22crash%3E%20bt%22%20%22Fixes%3A%22)

**核对来源**　检索以 Lore 全站正文为主，用 Brave 和 Exa 补查主题与回信，并从 Linux 主线提交回查邮件。打开原信的 *Thread overview* 可查看上下文。若链接直接指向讨论串，可在页内搜索 `crash>`、表里的函数名或 `Tested-by`。对照提交时，注意它修复的是最初错误、次生异常，还是后来回退的方案。发行版是否包含改动仍需核对具体构建。本文是案例选集，不能用来估算故障发生频率。

[返回症状索引](#index)
