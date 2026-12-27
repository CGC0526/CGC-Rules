# 正式验收与历史索引

## v5.0.0 · 2026-12-27

[正式版](https://github.com/CGC0526/CGC-Rules/releases/tag/v5.0.0) · [PR #50](https://github.com/CGC0526/CGC-Rules/pull/50) · [PR #51](https://github.com/CGC0526/CGC-Rules/pull/51) · [main 冻结](https://github.com/CGC0526/CGC-Rules/actions/runs/52050396730)（尝试 1） · [正式推广](https://github.com/CGC0526/CGC-Rules/actions/runs/52073743054)（尝试 1） · [正式 CSV](https://github.com/CGC0526/CGC-Rules/releases/download/v5.0.0/catalog.csv)

- 源码 `6f4da668b33fabf80a06d08e4ebdaa9541e3e1db`；产物 `597b884959225f61055bf8f49bd924db5e27b8f3`；产物树 `ac6641dc372d5ff82e28530a01268c73e41ac618`。发布时 Stable、v5.0.0 标签、Fixed 一致。冻结包 SHA-256 `a10b7b357e62bcfa4e523707e162833e5e6096130fc7428940921beadcb55ccf`，Receipt SHA-256 `15ec203e7b5fb0d0b7a9ec7e28f7aa644e728a0ee7cb23906585b5da02f3b132`，Manifest SHA-256 `37d101ff129308f623809d777a9d7185205a4f148e822ca052ec69a3fd098084`，目录 CSV SHA-256 `1e31da9ca69e4f09eae9c522c0e8a3be142afa66a5f69dfb8b5112523b8ad52b`。
- 发布流水线三个公开入口各回读 15,450 份文件（包含清单），300 条历史退役入口各返回 404；本次未新增退役。Stable 于 15:33:57（北京时间）切换，15:42:16 完成回读。DOT 独立下载冻结产物，逐一复算 15,449 条大小与 SHA-256，零遗漏、零不符；核对原始推广日志并独立对 14 个 Fixed 与 Stable 样本路径进行 28 次公开回读。正式证据包 SHA-256 `8763f7c202a0107a8a3bd9be10e70ffedbee7e5325e4e91af7d2b8c6a4e8fd39`。
- 普通服务 1,520、专项 87、组合 83，共 1,690 个 ID；五端规则文件 14,831（不含别名），453 个兼容别名与 300 条历史退役记录保留。15,284 个客户端规则及兼容入口与 E18 验收候选一致。以上数据仅代表 5.0.0 固定发布基线，不应用作之后的日常在库数量。
- [就绪修订后的真内核运行验收](https://github.com/CGC0526/CGC-Rules/actions/runs/52047763784) 包含 E18 原始、修订及 Translate 共 22 份 provider；十轮真实冷启动就绪后 280/280。此前首次失败、重跑及初始化连接损失证据保留；计数可读与监听端口就绪不证明数据面就绪。所有者已接受该启动风险，不宣称修订测试夹具已修复 Mihomo 内核。
- 两个 Translate 精确域和四个中国业务精确 DIRECT 意图保持；不扩大父/子域、不减损独立集。仓库策略元数据、参考组合测试与设备实际配置分别记录。Loon 完整配置有限真机覆盖不等同九份独立 provider 隔离验收；截至发布独立隔离 0/9，后续真实实机证据独立补验。其他客户端亦不得将静态或 Mihomo 模拟等同真机。
- 冻结与推广来源门禁均通过：区域来源通过，六族未改变输入保留已锁定 Stable 版本，不能宣称实时上游全部通过。保留未解除观察和告警，不以失败下载判定删除。
- 恢复演练恢复 144 个变化旧路径并保留 54 个新增路径，实际目标 15,284/15,284；损坏、缺失注入被拒绝，历史退役不复活。仅非可部署规则级契约；不得直接回指旧 Stable。参见 [恢复](RC-PREFLIGHT.md)。
- 站点 v19 已部署，正式备用快照与清单一致。生成器后续修订见 [PR #52](https://github.com/CGC0526/CGC-Rules/pull/52)，独立审查及回归单独跟踪；网站快照状态不等同 GitHub Stable 健康状态。首次正式自动调度及设备验收继续跟进。

## v4.2.0 · 2026-12-22

[正式版](https://github.com/CGC0526/CGC-Rules/releases/tag/v4.2.0) · [冻结 Verify](https://github.com/CGC0526/CGC-Rules/actions/runs/50943919519) · [推广验收](https://github.com/CGC0526/CGC-Rules/actions/runs/50946071155) · [构建证明](https://github.com/CGC0526/CGC-Rules/attestations/84914403)

- 发布源码 `8bef8f0801252f6b3dfa06358955a4b1e79c0c61`，Stable、Fixed 与标签 `b2abe38d65c79947e215747bff21b951acb7486c`，清单 SHA-256 `9bea78b4124811fb66585cf41e508877aeca9f8007ad76f9bffee70c2eb06eea`。
- 发布流水线三个入口分别回读 15,389 份路径（含清单），与上版相比无清单路径增删。五端订阅 14,777 份。全量回读与 Linux 内核验证不代表真机结果。
- [首次上游巡检](https://github.com/CGC0526/CGC-Rules/actions/runs/50951384788) 实际于北京时间 10:10 启动并生成告警账本；跨两个真实观察日的衔接留待下一次调度核实。

## v4.1.0 · 2026-12-20

[正式版](https://github.com/CGC0526/CGC-Rules/releases/tag/v4.1.0) · [合并前验证](https://github.com/CGC0526/CGC-Rules/actions/runs/50625550178) · [候选冻结](https://github.com/CGC0526/CGC-Rules/actions/runs/50625925545) · [发布回读](https://github.com/CGC0526/CGC-Rules/actions/runs/50626782781)

- 发布源码 `bca6450d20983deceb71356a679f0399067432e6`，Stable、Fixed 与标签指向 `106412606f774c16930a9fe70d18b0f97221a8ab`。清单 SHA-256 为 `1fa0a2e2c55456d13d30c991f1658f01a46ec43da7f451ba83c97ed7fe357cea`。
- 1,515 个单项、83 个组合、14,777 份五端文件。七组来源核验通过，Linux Mihomo 3,360 份 provider 运行态计数与清单一致。独立重建文件摘要一致，清单时间不同。
- 三种地址各验证 15,389 份文件（含清单），各验证 300 条退役路径返回 404。本次新增 22 条退出，旧 Fixed 对应文件已复核。新地区独立版范围更大，专项优先。
- 站点第 14 版已部署。iOS 真机导入、DNS、业务命中和首次定时运行待单独验证。按 [4.1 运维说明](V41.md) 继续维护。

## v4.0.0 · 2026-12-20

[正式版](https://github.com/CGC0526/CGC-Rules/releases/tag/v4.0.0) · [Verify](https://github.com/CGC0526/CGC-Rules/actions/runs/50574667762) · [发布与复验](https://github.com/CGC0526/CGC-Rules/actions/runs/50576617101)

- 源码 `1e962bc9c544f1c191b88c96f070db20c5d0f7a6`，Stable 与 Fixed `263397c128919b31b0d63ec27f3d2bb33d96d79d`。
- 提交、标签和 Stable 各回读 15,409 份，含清单自身。清单 SHA-256 为 `a3d6ab27cdc882068fff2c94e83d7a4dda184a2bcc69bfdd85a8ae85abd6dd32`。首次 Stable 遇 HTTP 429，同一审批复验成功。
- 1,515 个单项、83 个组合、14,795 份五端文件。检索站第 13 版的发布指针、备用清单和机器目录与正式包逐字节一致。五端离线测试通过。iOS 实际导入、业务命中与设备性能待测。

## v3.2.4

- [正式发布](https://github.com/CGC0526/CGC-Rules/releases/tag/v3.2.4) · [候选 Verify](https://github.com/CGC0526/CGC-Rules/actions/runs/50491529271) · [正式发布与签名](https://github.com/CGC0526/CGC-Rules/actions/runs/50492981017) · [正式目录](CATALOG.md) · [发布后在线目录](https://cgc-rules.pristinegenet1.chatgpt.site)。
- 源码：`659c5d1cda0dc8388b1cbb32bd2ea32ae71f0c6c`；产物：`ca4185ce92a25c310a3bc39c5afc4b6f6ea63d5c`；正式清单 SHA-256：`2da2caa1e21a15130ca26444d6ee5c896f5d28f21312a371d2e677ac961bea8d`。候选、已验证分支、Stable、Fixed 标签指向同一产物。部署后独立验证清单签名和 CSV 摘要；CSV 共 13,202 个订阅路径。
- 主分支候选通过五端静态验证和 Linux Mihomo 3,010 个文件 provider 配置检查。正式成品核对 13,815 个清单条目，另以 1,611 次在线请求独立核验变更、替换、历史 Fixed 与负例；公开目录 130 个文件读回一致。
- 按[迁移清单](../profiles/retired-short-paths.json)停用 278 条旧 Stable 别名，替换入口字节核对一致；保留其余 13,769 条旧路径、1,505 个旧 ID，以及历史 Fixed。两地区均提供独立版与补充版，详见正式目录；不把两者相加。
- 新流程在本次正式运行通过；同一产物恢复在隔离环境演练，未在生产环境制造故障。iOS 真机导入、真实业务分流、DNS 表现以及设备性能仍未验收。
- 现用操作见 [交接](../HANDOFF.md)、[验收标准](ACCEPTANCE.md) 和 [发布与回退](../RELEASE.md)。历史段中的数字和版本只代表当次验收。

## v3.1.0 正式验收（历史）

- 源码：`f6f4a4b72eeaa7aa4b9042c3defab27eec068d44`；产物：`02af85297473b76d6b8689a28626abb02fec728b`。
- 1300 独立服务、63 聚合包、3678 条有效规则、12287 份五端订阅、36 份 AI 索引文件，共 12328 个清单条目（另含清单本身）。
- [正式发布](https://github.com/CGC0526/CGC-Rules/releases/tag/v3.1.0) · [发布及签名流程](https://github.com/CGC0526/CGC-Rules/actions/runs/50428627019) · [发布前质量证据](OPTIMIZATION-V31.md) · [覆盖深度复核](DEPTH-V31.md) · [正式目录](CATALOG.md)。
- iOS 真机导入、真实网络行为及部分性能和独立备用托管仍待实测，不把静态或内核验收等同真机验收。
- 交接操作现统一由 [交接基线](../HANDOFF.md)、[维护](../MAINTENANCE.md)、[发布](../RELEASE.md) 规定。下列旧版记录仅作历史证据，不改变 Stable、Fixed 或审批制度。

# 3.0.0 正式验收（历史） · 2026-12-19

[发布与签名工作流](https://github.com/CGC0526/CGC-Rules/actions/runs/50417104345) 的 review 和 publish 均通过。[正式发布](https://github.com/CGC0526/CGC-Rules/releases/tag/v3.0.0) 于北京时间 08:23:40 完成。源提交 6b5a445a71bb0e971a27c05f9f45f4019b1b720a，产物提交 122060b62031ee6ba3d40b7be221f54ece21aaea。

独立重建比对 11383 个文件摘要及服务元数据全部一致。Fixed、Stable 各回读 11384 个文件（含清单）。清单 SHA-256 为 8bd47802787cc9a759dc4366529b109155e27d227061ad2b245da0605ff3a74c。目录 CSV 与 Release 附件摘要相同。

1200 单项、62 组合、3489 条母库规则。Surge 3790、Loon 1270、Stash 2528、Shadowrocket 1262、mihomo 2528。设备导入、真实网络与性能尚未验收。411 个单规则服务见 [深度表](DEPTH.md)。以下为历史记录。

# 2.0.0 验收与覆盖边界

2026-12-19 北京时间完成公开回读。构建时间以清单 UTC 字段为准。支撑记录为 [PR #2](https://github.com/CGC0526/CGC-Rules/pull/2)、[固定版本验收](https://github.com/CGC0526/CGC-Rules/actions/runs/50332304845)、[稳定版本验收](https://github.com/CGC0526/CGC-Rules/actions/runs/50332970444)。[首版报告](AUDIT-v1.md) 留作历史对照。

## 覆盖口径

811 个独立单项包含应用、服务、地区性接口、平台和专项集。另有 56 个聚合包。258 个单项只有一条匹配，可能是整段域名后缀，也可能只是单个主机。每项选择范围见 [目录](CATALOG.md) 和 [逐规则证据键](https://raw.githubusercontent.com/CGC0526/CGC-Rules/ebf54dc0ff6bc3c3ab19380eedfbac2d680d7f1d/provenance.json)。不能据此推算完整业务覆盖率。区域组不能代替全量 GeoIP。

母库精确域名 309 条、后缀 2240 条、IPv4 网段 14 条、IPv6 网段 8 条。较 1.0.0 净增加 2307 条，按归属、类型、值对比删除 0 条。网页筛选可直接查看单项明细。聚合内只对相同策略下被父项完整覆盖的成员消重。

| 客户端 | 可订阅文件 | 物理规则行 | 字节 |
|---|---:|---:|---:|
| Surge | 2605 | 16654 | 376587 |
| Loon | 875 | 5793 | 154350 |
| Stash | 1738 | 11136 | 316135 |
| Shadowrocket | 867 | 5568 | 148568 |
| mihomo | 1738 | 11136 | 316135 |

共 7823 个订阅文件，1311775 字节。物理行包括所有替代格式和组合，不作为覆盖量相加。另有清单、来源、许可等 6 个文件。

## 验证记录

- 7823 份通过静态解码、格式、清单、成员及边界检查。额外用 PyYAML 6.0.3 解析 3476 份 YAML。单文件无重复，2571 条母库均有来源键。非支持类型未引入，能力边界见 [矩阵](COMPATIBILITY.md)。
- 58 个明确路由用例 × 5 端。另逐域名做相似域与子域验证。23 个受保护主机 × 6 个专项或拦截集 × 5 端。209 项已登记父子交叉优先级通过。3303735 对规则的穷举校验与后缀索引结果一致。模型不复现应用层 DNS 解析或 REJECT 预匹配。
- Linux amd64 mihomo v1.19.35 经官方发布 SHA-256 校验。独立 CI 分批启动内核，通过本地 Unix 套接字读取每个 provider 的 ruleCount，1738 份实际条数全部相符。构建容器本地仅运行配置校验，内核运行验证在 GitHub runner 完成。
- 固定提交与 stable 分别从真实公开 raw 地址逐项读回，各 7829/7829 通过。清单摘要均为 74b06695d400f8185a3fc44444d81e257c2f7587e1abbbaedeec48138bc38f10。7823 对 CSV 链接逐条比对。v1 全部原路径与 81 个 ID 仍在。历史 Fixed 保留在原提交。
- 711 个 v2fly 源文件、许可证与 Telegram CIDR 共 713 项检查时无上游字节差异。源码及产物完成已知凭据模式和路径检查，未检出匹配。人工证据键提供归属线索，不能替代逐域名实网确认。没有引入个人配置。
- Linux Python 3.12.16，优化后的编译器同进程完整生成四轮为 842、514、479、477 ms，中位 496.5 ms。每轮的文件字典与线上发布版相同。不能据此估计 iOS 性能。
- 在独立临时 Git 仓库注入故障，恢复整棵树并保持历史，恢复后的树为 bfdfb5f08ae841cb9efb671296043f02ee07ba51。验证禁止直接切换至缺少新入口的旧清单。没有在生产环境做破坏性演练。
- 浏览器实测五端链接复制、医学分类、域名反查和 Fixed 复制。公开网站显示 811 单项、56 组合。引用 CGC-Icons 的 187 个公开图标地址，加载失败回退到文字。未做每枚图标的人工视觉认证。
- 未测 iOS 真机导入、当前全部 TF 分发、真实应用流量、设备负载和完整定时周期。PCDN 只有精确匹配的可选调度主机，未覆盖整张分发网。恶意域名清单暂不发布。实时失效、漏判和共享主机风险仍需长期复核。
