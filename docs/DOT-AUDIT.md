# DOT 日检独立审核 · 2026-12-30

基准 main 2ae8e2ce5527d77905ccd5f3d5b6d510acd79a8c，Stable 历史基准 597b8849。审核范围为维护流程。未重新下载线上全部正式产物。
[主线 Verify 日志](https://github.com/CGC0526/CGC-Rules/actions/runs/52672242590/job/163008764892) 显示 15449 路径、1690 ID 保留，3372 providers，Stable 同版未生成候选。#57–60 合并不表示上线。12/30 处置表独立统计 350 个唯一 ID，332 P1、18 P2，52 来源、298 引用。从 12/30 证据包解出 12/29 与 12/30 两份正式 ledger，回放 322 + 30 - 2 = 350，5 项原始逾期。350 个台账指纹逐项一致。按 #60 条件模拟新事件，两日存量各 223，12/30 为 122 跳转、96 个 403、5 个 429。当日实际 notices 中只有 1 项符合，且该日任务运行于 #60 前，不可声称已减少 223 次报警。正式 run 52653810586 使用 e13e4dbf，原始日志北京时间 09:21:32–09:22:50，852 引用检查 118，health 10:58:17–10:58:31，二者当天未重叠。09:15 专报当时仍引用昨日 322，不能与后来正式数相加。

|范围|现状与缺陷|最小修订与残余风险|
|---|---|---|
|A 通知|alerts.py routine_reference_notice 只处理 new P1。7 天且 3 个观察日后升级，不知道人工复核结果|保留原 notices、GitHub P2/P3 和 #60。DOT 按证据过滤仅因时间升级的已核引用，按期复查。未核条目归工作队列|
|B 时限|reconcile 的 overdue 不是 24h。分片缺席仍 open，换文档后旧 URL 可能永远不再被查|复用原 ID，私有台账追加决定，按当前时间离线检查。替代完成单列，过期回队，历史迟办保留|
|C 换源|monitor 负责取样，refresh.stage 可复用 observed 字节。原源长期失效时重复 retain 不解决业务问题|两次复核无进展即提交替代证据或换源候选。仅真实数据缺陷换源。须核身份、许可、固定原文与依赖、语义和地址差集、保护域、独立覆盖、五端和内核、性能与回退。不得以抓取失败删除规则|
|D 分级|原始 P0–P3 与运营 P0–P2 方向相反|机器仅显示原级别，人工只评一次 Stable 影响并指定责任。紧急即通报，不按数字映射|
|E 调度|upstream 04:17、周一 audit 05:17、health 06:37 北京时间，分工作流互斥。上游 65 分钟上限与周审理论重叠 5 分钟，排队可扩大。audit 并行 full health 和复用 Verify。引用 6 并发，HEAD 405/501 回退 GET，非每日全扫|保留独立发布验证，复用同轮观测与已有工件。记录实际排队、运行、分片、退避和耗时再调度。09:00 未到件先查旧证据并当日补查。未证实资源争用，不新增 cron|
|F 漏报|riskFingerprint 仅保护摘要，同码范围变化及同状态跳转换目标可能无新通知|运营绑定完整信号、成员和事件周期，记录跳转目标摘要，不访问目标。动态 URL 可能增加复核，安全优先|
|G 文档|ALERTS 和 SOURCE-GATE 保留旧版标题，HANDOFF 指向现行机制。MAINTENANCE 的 monitor/refresh 示例并非每日入口|以 upstream.yml 实际链路为准。下文只补运营层，不重定义 gate。Mihomo 启动风险保留，Loon 0/9 未测|

## DOT 接管步骤

仅在候选获准后使用。复用原私有处置台账，按时间追加决定，导出 UTF-8 JSONL，不上传私有数据。先校验正式工件来源、run/attempt、ZIP 哈希与原台账快照，用空文件试算获取 binding。运行：

    python build/dispositions.py .audit/upstream/ledger.json /private/decisions.jsonl

另存输出到独立临时文件，不覆盖输入。每行字段：
id、firstSeen、binding 原样复制自输出，at 为实际处置时间，review 为复检截止时间，均为含时区 ISO 时间。owner、reason、exit、trace 分别写责任人、独立证据结论及 Stable 影响、解除条件、证据或 PR/CI 定位。evidence 为独立证据 SHA-256，progress 为本次是否取得实质进展的布尔值。state 可用 benign、replaced、isolated、external、repair、candidate、merged。replaced 另填 successor 新 HTTPS 文档及 successorEvidence 复验证据 SHA-256。人工查证官方主体、原业务覆盖及引用实际生效后才登记，#58 两处、#59 十六处按 ID 映射，不按行数销项。旧 URL 未恢复仍计 open。原始正向恢复按 ledger resolved 统计（保留窗口内累计，非当日净增）。不明迁移、停服、根路径异常均须查业务证据。无可信证据保持 pending。

迁移时复核 350 条旧决定，缺原始时间或哈希不补造。旧指纹不自动授权静默。首次新增元数据可能需要一次复核。每轮正式观察后及 DOT 日检执行。退出 2 检查 stale、overdue、escalate，输入错误退出非零，停止沿用静默结果。pending 为尚缺有效决定，expired 单列复验到期。恰好 24h 为截止，超出才记迟办。风险变化立即复核，沿用原首次截止，历史 lateDecisions 不清零。重开按新事件匹配。原 P2/P3 及失效、两次无进展均须审阅。仅有效 benign/replaced 且无升级标记可从运营提醒移走。隔离、已合并状态仍须跟踪上线。

私有日志的真实性、证据内容、替代生效与审批由 DOT 独立核实，脚本仅校验结构、期限和关联。检查不常驻，日检间隔可能迟报，临近期限本轮提前处置。禁止因缺工件或退出错误报告零积压。无进展两次交替代取证或换源论证，禁止只改日期。HaGeZi 保护冲突保持隔离，GeoX 少 20 个精确域须比对实际集合，Sukka 日期与生产记录分查，CN BGP 查实际得失区间和路由。以上是审核用例，未重新采集外部生产数据。

候选回归入口 python tests/dispositions_tests.py，并纳入 tests/alerts.py。保留全部现有 CI。回退只撤维护代码，保留私有处置历史。不可借此发布或变更锁。


## 历史回放补充

20 个 ID 的最早观察早于首次正式记录。按 ID、同一事件和证据核实后，在决定之前追加 state=seen 行，字段 id、firstSeen（正式原值）、earliestObserved（较早时间）、at（登记时间）、evidence（证据 SHA-256）。只提前截止时间，不将预览导入正式历史。无首次决定精确凭据时不得用汇总复核时间推定历史准时率。新事件以新 firstSeen 关联，旧记录留存。证据失效后立即处理，过期数与未分诊超时分开看。

对证据包 bgp-old/new 按地址族分别合并后取集合差。IPv4 新增 140544、减少 1536，IPv6 同样同时有新增及撤回，不能凭净条数决定换源。geox-new4 的 GitHub 差集记录移除 20、新增 0。新增测试用模拟信号验证风险可见性，未独立重建 GeoX 二进制或核实线上 BGP 路由。六组测试入口为 python tests/dispositions_tests.py。

### 追加回放结果

对照两个 PR 的删除行及 main 的 overrides/evidence.json，#58 的 2 个、#59 的 16 个旧 URL 均已退出引用表，正式账本仍各有 2 和 16 个开放 ID。用合成替代证明分组回放，分别得到 replaced 2、16，原始账本深度比较不变。未据此认定新链接的业务证明已生效。真实 20 条早发现记录首次最小字段回放暴露 seen 错误依赖 review，修正后 20/20 截止提前。没有向正式账本或私有运营台账写入模拟结论。
