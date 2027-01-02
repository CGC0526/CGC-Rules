# 4.2 来源分层验收

## 判定与上游工作流

所有构建继续使用仓库内已审核、固定版本、字节哈希及选择器证据。全量 Verify、独立订阅、跨集顺序、许可归属和线上回读保持原标准。

| 情况 | 提交/巡检 | 冻结和首次推广 |
| --- | --- | --- |
| 所有来源核验通过 | 通过 | 通过来源门禁 |
| 未采纳新版、数量变化、数据暂不可用或 Sukka 最新产物超时效 | 记录原始异常 | 仅当对应输入族与上一 Stable 源码逐字节未变化时，允许保留已验收快照 |
| 已改变的来源族存在待核项 | 记录，继续其他测试 | 阻断，重新复核该族，并验证固定原文 |
| 许可或来源身份变化、固定原文或来源说明哈希不符、来源说明实质变化 | 记录高风险 | 阻断 |
| 许可/身份端点可证实的暂时连接失败 | 记录 | 未换锁的族允许保留快照；换锁必须恢复检查 |
| 地区固定上游无法复现、未知状态、无结构化证据、程序异常、基准不存在、输入树不干净 | 记录失败 | 阻断 |

当前采取保守的来源族粒度。任一族改变时，该族所有来源仍须通过严格核验；兼容层与其直接依赖族联合检查。独立网络快照按下节取证。v2fly、网络、HaGeZi、Sukka、兼容层、GeoX、地区分别保留结果。未分类的来源路径变更触发所有族的严格核验。没有自动引入上游数据的权限。

## 独立网络快照

只对已审核依赖图中的 cn-bgp-ip 快照轮换启用。服务声明直接读取网络输入，Compat 的复用路径及 GeoX 的比较数据均未引用该产物。使用 52440f8 的构建、规则、配置、人工例外及来源树核对这一关系。该提交只证明依赖关系，数据差异始终对照上一 Stable 对应的源码。

仅允许同时改变原始数据和网络锁，锁中仅该记录的固定版本、同项目同路径的固定 URL 和数据摘要可变。原文摘要必须匹配。不满足条件、无法读取证据或出现新依赖时恢复原联合检查。成功时 baseline.dependencyProof 记录完整依赖基准，network 仍须通过实时核验和固定原文回读。其他来源保持原判定，critical 和异常检查仍阻断。IP 增删的专项审核与所有者推广审批保留。

## HaGeZi 官方快照与等价别名锁的原子轮换

HaGeZi 的完整精确过滤包由 bulk 生成器提供；兼容注册表中仅 `equivalent-ads-hagezi-light-hagezi` 复用同一 `Surge/domain/ads-hagezi-light.list`，不属于独立 GeoX 数据。以 871702daf96f1c7f527781b6351bea8961aae399 的已发布构建图为依赖证据。只有三条 source 路径（bulk 原始 gzip、bulk 锁、compat 锁）同时变化、兼容锁中其余记录逐项不变、等价别名的固定地址/原文/条数/选择器/语义哈希均与 bulk 新旧原件匹配时，才判定仅 bulk 数据族发生实际轮换。许可证、项目身份、保护域及其他字段不得随轮换改变。

构建/规则/配置/其他源/保护证据有任何额外变化即恢复全族联合门禁；独立的普通引用证据更新只能在原 bulk 与 compat 证据不变时并存。来源检查程序、许可/身份等 critical 信号、未知错误、地区固定证据、bulk 实时及固定原件严格检查仍必须通过；没有允许失效或未知输入绕过。候选修订不改变 formal promotion、原始告警、审批或历史 Stable。证据无效时仍按原规则阻断。

## 基准与执行

- 以明确的上一 Stable **产物提交**读取其 manifest.json 中的 source 字段，获取该不可变源码提交。比较该源码与当前检出的 HEAD 下 sources/ 及 LICENSE 的 Git 路径与内容。不得使用 PR 基准、上一日监测结果或人工清空旧锁替代正式基准。
- 选择器变化仍需独立测试、来源证据和人工审核；没有修改输入锁并不意味着可以随意增加、扩大或删除规则。
- 监测器发出结构化 drift、temporary、critical 信号，保留原始日志。退出状态不明、信号缺失或格式不合法时不能豁免。地区固定版本复现永不允许降级。
- 与源证据相同且文档内容只改变 HaGeZi 已知自动生成的数量表格及 Stamus Labs 统计时，可标为展示数据更新。链接、表格业务文字和许可内容仍逐字比较。其他项目不采用此项特例。
- 发布门禁对已换锁族验证固定的原始资料和许可证据；无不可变版本的受支持生产端点必须以锁定内容哈希通过实时严格检查。HaGeZi 和 Sukka 独立核验现有固定原文与许可，避免最新数据变化掩盖固定地址异常。
- main 冻结和首次推广独立执行同一门禁；Stable 租约、所有者审批、候选回执、来路证明和全量回读不变。

只读复核命令（在干净源码克隆执行）。

```sh
git fetch --no-tags --depth=1 origin refs/heads/stable
prior=$(git rev-parse FETCH_HEAD)
python build/upstream.py --observe --prior-stable "$prior"
python build/upstream.py --prior-stable "$prior"
```

第一条 Python 命令为观测预览，第二条为正式来源门禁。省略 prior 时保留传统全上游严格模式，不能当成正式发布门禁的替代操作。两条均不发布。报告 .audit/upstream/checks.json 包含原始检查、信号、基准、变更族、逐项 pass/retain/block、固定证据检查和 releaseGatePassed。PR 观测工件、冻结工件和推广工件保留供审计。

## DOT 维护边界

每天复核 drift 与 temporary，继续调查新增、删除、时效、来源及误匹配。retain 是保留历史已验证数据的发布结论，不能用于批准新数据。对 critical 优先调查实际权利、项目身份及固定证据，修复后重新走完整回归；禁止添加通用忽略关键词或伪造信号。已采用的错误、泄露、许可风险仍应使用发布暂停和经批准的回滚流程处置。

每日调度的持续告警、回溯与独立候选机制见 [ALERTS](ALERTS.md)。它只读取正式门禁结果，不能覆盖任何阻断。

## HaGeZi 官方镜像迁移候选（2026-12-31）

原 GitHub 主仓库、实时数据、固定数据和许可端点同时返回 HTTP 404（PR #69 的独立 CI 与本地严格复查均复现）。作者在其 GitLab 镜像 README 的 Official Mirrors 节明确列出自身 GitLab/Codeberg 仓库镜像与发布周期。本次候选只使用该 GitLab 官方镜像，不扩展至任意主机；固定提交 `7e3ba800ead5391be64aeac3a17f73629301387b`，实时/固定列表与已审 #68 快照字节相同，SHA-256 `82c839e0b5dd38e725fd8979a7b17fabc3a9d0b93012ac4b43841a4ac6e3dbbb`，101841 条，保护域及规则语义不变。许可原件以镜像固定提交和实时文件交叉核验，两者 SHA-256 `db36d9fe22b7086e1a6a379a0e6be023e58c7dbae82a626fd79b42913bf7a3c6`；与原 GitHub GPL-3.0 仅在末尾应用说明两处将作者/年份占位改为 2026 Gerd，条款未改。README SHA-256 `0bf5c00b8d03b87cd1a40092afbe49a1c7bc89b50a8806eb4ba9a6aac9998`，原版及其历史固定来源仍在历史提交中保留。

只改变已知 bulk 与唯一等价别名的来源与许可证据；兼容项目键保留，非本来源项目的所有锁记录保持原样。新增路径限定为作者官方 GitLab 这个仓库的相同格式、固定 SHA、README 和 LICENSE。实时和固定原文/许可严格校验，不允许仅遇到 404 自动降低门禁或静默换源。原 GitHub 证据不可访问不等于删除规则。此候选不改来源族分类或 `decide`；由于来源切换包含许可证据和兼容注册表，现行保守联合门禁仍按原标准执行。若其他来源族连带阻断，应依据独立依赖证据另行审核，严禁把本候选通过等同正式发布。

16:47 独立补查：作者在最新固定 README（3058e76b882f98f59de30864b0d7be0106aa0d61）明确确认 GitHub 账户暂停，并推荐 GitLab 官方镜像。两次 README 差异包括该公告、镜像图片链接、每次生成统计；GPL-3.0 文件与此前 GitLab 固定原件字节一致。最新固定数据版本 2026.1231.0754.10，102122 条（较已验证 101841 +671/-390），实际保护域交集 0，实时/固定数据 SHA-256 36fa5d7384b476006357b389f792a83980fbb27c1e406256f3c30249c65c4e1c；来源说明 SHA-256 fb6f01e102b98225f5bc2c931a2c0d1b20242315ee69486876b184b744667cd2；来源清单 sources.md 实时/固定与前次一致。第一轮候选与失败的来源 gate 证据保留，最新快照必须独立复验，不以旧快照校验代替。变化仅限可选过滤包。
全量增删与当前业务核心逐一比对，新增 6 项交叉：`httpdns.baidu.com`（原 HTTPDNS 精确规则已存在）、`includemodal.global.ssl.fastly.net`、`incoming-data-sense360.s3.amazonaws.com`、`mos-howl.api.intl.miui.com`、`telemetry-collector-1200739515.us-west-2.elb.amazonaws.com`、`trck.www4.zellepay.com`；删除项无核心交叉。除现有 HTTPDNS 专项外，其他精确主机业务用途尚不能仅凭域名证实为无害，全部仅处于可选过滤包（默认禁用，需单独评估），不纳入业务规则、不扩大父域、不动配置。正式发布需明确验收与风险判断。 

### #70 合并后的独立联合门禁证明候选

由正式 v5.0.2 产物 `504c8f68ea805eeceef6c71f23dd9d9a3e0d9208` 的 manifest 锁定发布源码 `871702daf96f1c7f527781b6351bea8961aae399`，并绑定 CGC 已批准的 #70 合并树 `e7ab19d5a1f70d86a5dab4af3a42b4da4138b4c3`。独立复算发布基准为 92861 个精确域（不是中间候选 101841）；最新为 102122，实际 +13736/-4475，保护域 0。兼容数据不能靠数量推断：87 条兼容记录仅 `equivalent-ads-hagezi-light-hagezi` 变更，8 项项目元数据仅 `hagezi/dns-blocklists` 变更，82 个独立快照及 4 个其他复用输出保持锁定；GeoSite 55 个比较、GeoIP 2 个条目、选取 gzip、服务表和重叠表保持原 blob。编译器先输出独立 bulk，再由兼容别名验证同一已有输出，不另造 GeoX 或服务规则。正式 review 工件中唯一受影响 ID 是 `ads-hagezi-light`，无 ID 增删及优先级相对变化；包默认禁用且需人工评估，不能将过滤包增长等同于业务覆盖提升。

原始证据：[#70](https://github.com/CGC0526/CGC-Rules/pull/70)，[候选 Verify](https://github.com/CGC0526/CGC-Rules/actions/runs/52934297670)，[主线 Verify](https://github.com/CGC0526/CGC-Rules/actions/runs/52975323018)。候选 review 工件 18318070289 SHA-256 `2523bc94699ff7687e8e96dbc55bfa0d82c35f3ceda33dc463507a236b2ecae2`；upstream 工件 18316457475 SHA-256 `62702847225a8f0afaaaa298adca430c76656d11f73dfef1048c4ff678591722`；两 ZIP 实际解包 CRC 及 SHA 均通过。原门禁 bulk/regional pass、v2fly/network/native retain、compat/geox block，14/10 个独立漂移，0 critical；不能把观察 job success 解释为来源门禁通过。

本候选只针对上述发布基线、批准迁移树和三份证明变更（本文件、source_gate.py、architecture.py）的精确树差异。其他锁、消费者、配置、保护范围、来源、许可证、工作流、路径类型或未知变更均拒绝缩小联合范围；不扩展到其他 GitLab 项目或一般未来镜像迁移。在线证明用既有拒绝重定向的取证函数重新请求实时及固定数据、许可、README 六个严格 SHA-256，以及实时、固定和 #70 较早审核固定提交的 sources.md 三份字节；核对原 GPL 固定许可的仅两处占位变更、独立选择器语义、唯一别名及来源图。只有严格全部成功才能将本次变更族限定为 bulk；证明异常记录 migrationProofError 并阻断 bulk，不能悄悄降级。原始七族检查照常执行。

兼容与 GeoX 仅允许旧锁上有已知 ID、分类、旧哈希和新哈希的独立 drift 进入 retain，不允许迁移 alias、身份、许可、不可达、缺失或未知信号进入 retain；仍须兼容检查确认迁移别名和许可、文档权威。区域固定复现和 critical/异常运行的阻断不变。证据记录在标准 checks.json 的 baseline.migrationProof.hashes；正式发布流程及版本不变。未来其他变化恢复原 strict 联合门禁，不延用此一次性证明。

首次真实 #71 观察工件 18335900107（[Verify 52977904029](https://github.com/CGC0526/CGC-Rules/actions/runs/52977904029)，SHA-256 `d095c51ca32bc3b9b4f788535ee3c98cc51c7ef31de060a3fb7b752b27677e74`，ZIP CRC 通过）独立取得九个端点；实时/固定/较早固定三个 sources.md 的 SHA-256 均为 `6ceec9debfb4319a703ffd2c9466517d20925f28d47cd3c6e8c62bfd7cff8656`。据此把依赖文档哈希也显式固定；即使三个端点同时返回相同但改变的内容也必须阻断。初次真实 CLI 的原始 compat 14 项、geox 10 项信号与 #70 工件逐项完全一致，均 retain，bulk/regional pass，其余 retain，releaseGatePassed=true。该结果只对应第一次候选，固定新增哈希后再次以最终 HEAD 的真实 CI 为准。

此证明也拒绝额外 VERSION 变更（含未来正式补丁版版本号）：本轮仅核验工程迁移，不自动授权发行。下一次正式发布如需版本号递增，须由 CGC 另行确认并独立复核精确候选树；不得以本证明代替发布审批。bulk 的严格观察仍须产出全部八项实时/固定数据和许可正向证据；缺少其中任何证据即使进程退出 0 也阻断。

## HaGeZi 主源恢复与双源长期证明（2027-01-01 候选）

本节取代上文 #71 一次性证明的执行逻辑，上文仅作历史审计记录。原 GitHub 恢复，主源回到 hagezi/dns-blocklists，GitLab hagezi/mirror 为固定且独立验证的备用证据，不自动切源。正式发布和 5.0.2 Stable 未动。

- 主源固定 5ac27a8d9f90663d547dd56a9460479d55e4b884，镜像固定 b69bb47573c0fb9b989ddc0ca2f965b97d04af00。两端实时及固定数据完全相同（102131 exact，SHA-256 eed7a43628d78bafd62cdf90b2bc4c87c26703713b8b4bd4b61f61f444a5fb7e）。
- 主源 GPL 恢复正式旧字节，镜像仅替换两处 GPL 作者/年份占位。固定 README、sources.md、replace.txt 各自 SHA 写入 bulk lock；主源 README 仅经现有精确统计行规范化加外部空白处理后与原正式文档一致（保留徽章文字和链接）。镜像 README 与 sources.md 独立验证为主源文本经过固定的 11 条字节替换所得；禁止执行上游脚本，不把镜像机械改写的第三方地址当作新依赖。
- canonical sources.md 相对旧正式主源增加三个已在 #70 审批镜像来源图列出的来源（Tekushi、SiberKapan、NetAPI）；本轮两边来源图无新变化。两边完整来源图、转换策略、GPL 文本和 README 非统计内容仍严格固定。真实变化单独审查，不修改这些权威指纹来迁就日常数据更新。
- build/hagezi.py 独立验证固定证据及实时证据。两端同步的新数据也只进入候选隔离；分歧、不可达、固定哈希不符、文档/依赖/身份/许可变化必须阻断，不能静默切源。GitHub 与 GitLab 项目/所有者 ID 通过真实 API 验证。实时和固定证据的逐端点实际 SHA/大小记录在原始 CI 日志，预期固定 SHA 与结构证明保存在 checks.json。
- source_gate.dual_structure 仅当已发布源码、#71 已审依赖树、候选精确路径及唯一等价 alias 相符时建立初次独立证明；未来已发布双源基线允许仅数据、bulk lock、alias lock 和该项目记录同步轮换。其他 86 锁、其他项目、GeoX 选择及依赖、保护域、规则/配置/工作流/消费者或非 5.0 同线单次 patch 版本号增量仍走联合严格门禁；证明失败也阻断 bulk。兼容与 GeoX 的已知独立漂移只可 retain，critical、区域固定、未知及运行异常照常阻断。
- DOT 形成后续候选时，取得双方不可变提交，复核全部固定证据与实时一致性，同步四个数据/锁文件，保护域和五端验收保持不变。bulk_watch --stage 双源漂移时拒绝旧的单源部分 staging，不自动替换锁；不增加调度或新写入任务。正式版本号及发布若需变化须另行批准与复验；结构证明仅允许 VERSION 在同一 5.0 线按一个 patch 递增，不构成批准。

## v5.0.3 一次性联合依赖证据（草稿，2027-01-02）

本次不改变源数据、不批准发布。正式 v5.0.2 Stable
`504c8f68ea805eeceef6c71f23dd9d9a3e0d9208` 与正式源码
`871702daf96f1c7f527781b6351bea8961aae399` 仍为唯一发布基线。
#73 已审源旋转 `463ea1a7d7ef500dc1d2c35397fe1d6c72893043` 的原始结构检查通过，
但 #74 合并树 `1fb5e0765d1998e7e0eedc35a5e50395ec3a47d5`（tree
`eb90d686619ed3542bfe6218886e717cd7bc36c9`）的原门禁失败，故不能直接沿用 #73。
#74 最终候选 Verify 53276155722，review ZIP 18456134872 SHA-256
`823c8a7f944e42e55bdaa1b407774f651ef151bc5dc64ba5c6eddd2fa9abcf84`，
upstream ZIP 18455609729 SHA-256
`80490cd0955d08f3b0e6a058abfca1f14eb4547dc5ff3e2c3a5c3b0c9cb0d2e8`；
CRC 分别 2/2、84/84。真实来源 complete=true、releaseGatePassed=false，
bulk/compat/geox block、regional pass、其余 retain，critical=0。主线
53283317637 工程通过（4074 Mihomo providers、8 MRS），因版本仍是 5.0.2 未冻结候选；
review ZIP 18459634634 SHA-256
`5a232129a2f7a14bb49c0eda4ab1b9a4341fb210c4f523d0530585c901655848`（2/2 CRC）。
旧失败记录保留。

一次性代码证明严格绑定上述 #73、#74、正式基线及仅 `5.0.2→5.0.3`。
它验证 #73 到已审 #71 的原始精确差异，确认 #73 到 #74 没有源文件变化，
并固定本次候选的完整递归 Git 树指纹（每个路径、mode、type、blob ID）。
唯一自引用的 source_gate.py 指纹常量行规范化为 64 个 ASCII 零再计算该 blob ID；
无其他排除。合并 commit 只有相同树才可沿用此证明。额外代码、数据、配置、文档、
旧保护规则、锁、未知路径或模式的任意一个字节变化都恢复原联合阻断。不是泛化路径白名单，
不能扩展到未来另一棵树或日常滚动。未来新发布需另行依赖审查。

`tests/joint_rotation.py` 在原 Verify architecture 测试中对精确候选重建三棵树：
已合并 main、仅恢复四个正式源字节的对照、versioned 精确候选。
逐文件实际 SHA/大小核对所有 18608 路径。源旋转仅允许 9 个 HaGeZi canonical 五端输出、
9 个相同短名 alias、4 个源产物与 2 个 AI 元数据不同，唯一受影响 service 是
ads-hagezi-light；所有其他独立 ID、规则、GeoX、保护、优先级和 #74 新增均相同，
2041 ID、300 历史退役、0 路径删除。版本候选相对已审 main 只允许 AI releaseVersion
变化，不允许任何规则或源字节变化。原字节负例通过临时 Git index/objects，不执行注入代码；
测试收据仅为本地绑定负例，绝非冻结候选或 promotion 审批。原真实固定/实时 HaGeZi
身份、GPL、README、来源图、镜像同字节、保护、唯一 alias/86 其他锁、已知漂移和
critical/unknown/区域/异常运行门禁均保持原实现。线上漂移绝不通过该结构证据消除，
即使工程全部成功，只有真实 strict source gate 通过且获 CGC 单独批准后才能冻结与发布。

### 单次固定快照替代候选：实际 strict 漂移后独立列示

原零源改动 draft #76 HEAD `871465cd03f2c0400ab0ecfae8adb5030b0257a4` /
tree `c1ded9ac950da6c1df122ef1f0135d26bac834cd` 保持原证据与草稿。
其真实 Verify 53284741884 observations ZIP 18460067858 SHA-256
`d366d3a898fd8f2f42a64de596c82f0571d3d7802d22af97babc373b1b405375`（84/84 CRC）；
complete=true，releaseGatePassed=false，联合结构证明成立，GeoX retain；
bulk 与 compat 因真实 HaGeZi 同步漂移缺少 data 确认而 block。未改变或重跑原 CI。
旧锁 101969 exact / 2027.0101.1900.36 / SHA-256
`83357821f07c9b364530815f50ada84ce63f4adfb7849f3b7b449c16946b8573` 保留于 main 和 #76。
首次本地及真实 CI 同时实证新主、镜像实时数据一致，权威固定与实时身份/许可/README/
来源图均通过。单次查得与该首次实取完全同字节的不可变提交：
GitHub `22d13df35cf650f947a26eeb7ffd62a26185a2d1`、
GitLab `daf416dead027bb77ae8a6a00e335a9eef149ec0`；
固定双源独立复核同 SHA-256
`0e89f0fec88b6e0a34922261082df2f1dc09d9a52b76f2d78933392e6f77cd3d`，
102330 exact / 2027.0102.0751.57，较 main +790/-429，真实保护域交集 0。
GPL、源图、转换策略不改，双端 README 仅经原严格 authority 方法验证；
所有其他 86 兼容锁、其余项目、GeoX 输入、保护和配置保持原字节。
本替代候选只旋转上述四个源路径；新指纹精确绑定 #76 对照和本次固定快照，
不允许未来滚动候选自动采用，也不扩大 source family、信号、发布门禁。
四棵树独立重建：原 main、旧正式源控制、替代候选、替代候选恢复 main 四源控制；
先证明版本控制相对 main 0 非 AI 元数据字节，再证明新源相对该控制仅同一可选
HaGeZi 9 canonical/9 short alias 及 6 相关元数据变化，并复核实际新增/去除精确选择器。
若该唯一快照真实 CI 仍漂移，保持阻断，不再追逐新数据；无生产写入、合并或发布授权。

### v5.0.3 后纯数据轮换（工程候选）

初始信任根为经正式发布的 0275f793 / f627e64f 和 docs/v503-receipt.json 的独立固定摘要。每次核远端 stable、tag、candidate 和 verified。首次只允许本次完整工程树加四个输入，后续前后工程树均须匹配同一摘要。摘要覆盖递归路径、模式和对象，排除单独验证的四个普通文件及 VERSION，规范化摘要自身。原双源语义与在线 gate 仍须完整通过。联合变更另审，拒绝重算摘要夹带业务。

后续发布需原 owner 流程在 restore 后对 manifest 及 receipt 签署证明，发布时上传并回读同名收据。下次从对应 Release 取回收据并用 gh 验证两份证明、仓库、工作流、main 和源码，核父产品及树。缺失、超时或权限不足停止。此流程不补写旧 Release。发布前须另验签名权限和资产上传，新路径尚无真实后继发布实证。

tests/rotation_test.py 用历史固定字节构造临时 Git 对象，仅验证结构，不能代替新数据实时取证。发布基线变化后历史四引用不再都指向旧 stable，不应以旧 stable 运行实时探针。每次业务联合变更须独立审批及四组重建。
