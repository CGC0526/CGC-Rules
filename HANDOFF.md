# DOT · 当前正式交接基线 v5.0.0

2026-12-27 15:33:57（北京时间）Stable 已正式切换，15:42:16 完成公开全量回读。DOT 依据所有者 2026-12-27 发布后统一授权接管长期稳定维护；Codex 负责重大工程及新架构，Cherry 负责真实客户端验收。所有者保留最终决策权。暂不主动启动 5.1 或 6.0 大型开发。

[正式 Release](https://github.com/CGC0526/CGC-Rules/releases/tag/v5.0.0) · [冻结 Verify](https://github.com/CGC0526/CGC-Rules/actions/runs/52050396730)（尝试 1） · [推广任务](https://github.com/CGC0526/CGC-Rules/actions/runs/52073743054)（尝试 1） · [正式验收](docs/AUDIT.md)

- 发布源码：`6f4da668b33fabf80a06d08e4ebdaa9541e3e1db`。
- Stable 切换时的产物、Fixed 与 v5.0.0 标签：`597b884959225f61055bf8f49bd924db5e27b8f3`；产物树 `ac6641dc372d5ff82e28530a01268c73e41ac618`。
- Release Receipt SHA-256：`15ec203e7b5fb0d0b7a9ec7e28f7aa644e728a0ee7cb23906585b5da02f3b132`。
- Manifest SHA-256：`37d101ff129308f623809d777a9d7185205a4f148e822ca052ec69a3fd098084`。
- 正式发布证据包 SHA-256：`8763f7c202a0107a8a3bd9be10e70ffedbee7e5325e4e91af7d2b8c6a4e8fd39`（原始证据由所有者保存，独立复核已比对；非公共订阅）。
- 1,520 个普通服务单项、87 个专项、83 个组合，合计 1,690 个 ID；五端规则文件 14,831 份（不含别名）。清单记录 15,449 份文件，含清单本身全量回读 15,450 份。历史退役路径 300，本次新增退役 0。
- 此处为不可变的 5.0.0 历史发布基线。后续日常观察、候选或文档提交不得覆盖这些历史数值；当前维护基线另按实际公开 Stable 与发布回执核验。

## 5.0 接管职责与未关闭项目

1. 正式发布工程复核已通过，旧验收证据复用；网站生成器 [PR #52](https://github.com/CGC0526/CGC-Rules/pull/52) 为单独工程候选，不绑定新规则发布。先独立复核精确覆盖、五端地址、主题布局、图标、备用快照与 CI；备用快照不等于 Stable 失效。
2. 真实配置验收与五端工程测试分开。Loon 独立隔离仍为 0/9：global-plus、mainland-regional、media-cn-expanded、overseas-regional、government-cn、samsclub-cn、yonghui、teld、tencent-meeting-cn。只有分别加载单一 provider 的真实证据才能增加通过数；完整配置加载、静态验收及 Linux 模拟均不替代。禁止为了验证而擅自重启、切换或修改使用中的私人 VPN。
3. Mihomo 初始化阶段存在真实连接丢失风险；所有者已明确接受。测试就绪夹具修订并非内核修复；保留首次失败日志、22 份内核验收及十轮就绪后 280/280 探针记录。
4. 保留既有 GitHub upstream、health 与周审，核验 5.0 后首次实际触发、来源锁、跨日告警与自动构建结果。见 [维护](MAINTENANCE.md)、[来源门禁](docs/SOURCE-GATE.md)、[告警处置](docs/ALERTS.md)。计划时间不等同实跑；禁止重复建设自动化。
5. 一次只允许一名写入者操作同一候选分支。日常可只读审计、复现、独立测试、建立隔离候选和草稿 PR；未经所有者另行批准，不直接推 main、不合并、不发布、不切 Stable、不修改历史 Fixed、不退役/恢复退役订阅、不改变总体架构或降低任何验收标准。5.0 发布许可不延续到后续发布。禁止公开私人配置、令牌及其他凭据。
6. 保持正式规则集独立完整；允许合理跨集重叠，仅做语义安全的集内去重。不以短时不可达、单次上游失败、用途未明或单纯数量缩减删除规则。P0 立即报告所有者并保留证据，P1 建候选复核，P2 汇总治理；不自动换源或推广。按现有 [正式发布审批](docs/PROMOTION.md) 与 [回退](RELEASE.md) 执行。 **两套分级分开：**此处 P0/P1/P2 是维护事件影响和用户处置优先级，不是 upstream 原始告警等级；[ALERTS](docs/ALERTS.md) 中原始 P0 为纯展示/字节变化、P1 为普通变化、P2 为潜在风险、P3 为许可/身份或检查及发布门禁阻断。报告保留两套标签并据实际 Stable 影响研判，不改原始告警等级、升级条件、统计或来源门禁。

## 5.0 Beta 与历史恢复参考

| 仅历史用途 | 固定提交 |
|---|---|
| archive/5.0-device-test-03668e5 | `3e15b03b788c7f562ac2c81394e2d7099d4cb9f7` |
| archive/5.0-r3-device-test-03668e5 | `7f37b769189b4950716d42c4ef3dbd4681bb7ad3` |
| archive/5.0-r3-device-test-e18-f1ead11 | `56613e930ed9f8c492a70cb6b3c6f5cfb792f67d` |
| verified-4.2.0 | `b2abe38d65c79947e215747bff21b951acb7486c` |

保留原完整 SHA 及档案引用，不再将 Beta 分支用作日常入口，不维护其规则内容，不删除用户私人 Beta 备份。5.0 增加的 54 条订阅路径必须保留；禁止直接回指旧 Stable 丢失新入口。恢复演练仅为非可部署规则字节契约，真正恢复需独立、更高版本候选和正式审批，详见 [RC 恢复契约](docs/RC-PREFLIGHT.md)。

## v4.2.0 接管基线（历史）

[正式 Release](https://github.com/CGC0526/CGC-Rules/releases/tag/v4.2.0) · [冻结 Verify](https://github.com/CGC0526/CGC-Rules/actions/runs/50943919519)（尝试 1） · [正式推广](https://github.com/CGC0526/CGC-Rules/actions/runs/50946071155) · [构建证明](https://github.com/CGC0526/CGC-Rules/attestations/84914403)

- 发布源码：`8bef8f0801252f6b3dfa06358955a4b1e79c0c61`；Stable、Fixed 与版本标签：`b2abe38d65c79947e215747bff21b951acb7486c`。
- 清单 SHA-256：`9bea78b4124811fb66585cf41e508877aeca9f8007ad76f9bffee70c2eb06eea`。发布作业核验 Fixed、标签和 Stable 各 15,389 份路径（含清单）；五端订阅为 14,777 份。
- 2026-12-22 10:21（北京时间）所有者恢复日常维护。先读 [4.2 说明](docs/V42.md)、[来源门禁](docs/SOURCE-GATE.md)、[告警处置](docs/ALERTS.md)、[维护](MAINTENANCE.md) 和 [发布审批](docs/PROMOTION.md)。未经单独批准，不合并、不发布、不切 Stable、不退役订阅、不降低审核标准。
- 保留现有 upstream（北京时间 04:17）、health（06:37）和周审，不因计划时间推定已运行。首个新账本见 [upstream](https://github.com/CGC0526/CGC-Rules/actions/runs/50951384788)，第二个真实观察日再核对历史继承。保留来源锁与人工例外；分开记录静态、Linux Mihomo 及真机结果。

## v4.1.0 接管基线（历史）

以 [v4.1.0 Release](https://github.com/CGC0526/CGC-Rules/releases/tag/v4.1.0) 与 [v4.1.0 Fixed 清单](https://raw.githubusercontent.com/CGC0526/CGC-Rules/106412606f774c16930a9fe70d18b0f97221a8ab/manifest.json) 为准。交接时复核二者和签名，不把 main 的文档提交当成新发布。v4.1.0 源码为 `bca6450d20983deceb71356a679f0399067432e6`，正式产物为 `106412606f774c16930a9fe70d18b0f97221a8ab`，统一目录含 14,777 个五端订阅文件。

## 4.1 接管任务

先按 [4.1 运维说明](docs/V41.md) 只读复核下列项目。获得用户接管指令后作为唯一维护者继续日检和周审，沿用发布审批。

- 已覆盖并通过离线测试。机器目录与同名选型见 build/selection.py、tests/site.cjs。保留专用策略在地区兜底之前，地区补充版已退役，按[替换表](profiles/retired-regional-paths.json)迁移 22 条路径。新增交叉须人工复核。
- 已补并通过静态验收。按 tests/standalone.json 单独加载正式集，跨集重叠仅提示顺序，禁止据此删减。域名和网段分开检查。双向包含与局部交叉复核见 tests/independent.py 和 build/coverage_map.py。
- 留待 DOT。以 4.1 Fixed 重测 YouTube、OpenAI、Apple 账户与推送、大陆兜底。分别记录单集覆盖、全库存在及真机命中。173 个官网入口不推断完整业务。禁止整包照搬。保留人工例外，重大策略变化、服务退出或旧链接删除先请用户确认。
- 发布复核已通过。大批量回读曾遇 HTTP 429，已加入限速及退避，复查首次计划调度日志，维持全量哈希验收。

接手先读 [正式验收与历史索引](docs/AUDIT.md)、[验收标准](docs/ACCEPTANCE.md)、[发布与回退](RELEASE.md)、[发布详解](docs/PROMOTION.md)、[维护](MAINTENANCE.md) 和 [设计](DESIGN-STANDARD.md)。一次只允许一名写入者。保留已有日检和周复核，不另设并行写任务。日常更新可形成候选，不替所有者批准发布。不将任何私人配置或图标变更写入本仓库。

- **发布：**主分支 Verify 先核来源、许可、五端格式和链接连续性，再锁定产物。所有者凭同一次 Verify 摘要的三个值批准，涉及退役还需同一次运行的 retirement_approval。正式发布还原同一份已验产物；验签、Fixed 与附件核对完成后才切 Stable。
- **恢复：**先比对 Stable 和发布各引用，再按发布文档续跑同一份已批准产物或回退。不遇红灯就重建；不改写旧 Fixed。
- **规则与链接：**优先补重点服务覆盖，保留人工例外。大陆与海外各保留一套可独立使用的兜底规则。允许精确退役已批准的旧 Stable 路径；原 278 条旧别名，[迁移对照](profiles/retired-short-paths.json)保留可查；不要据此删除其他入口。
- **验收边界：**五端静态检查和 Linux 上的 Mihomo 内核检查不等于 iPhone 结果。iPhone 实际导入、DNS 和业务命中仍需按客户端及版本分别记录。

## 历史交接资料

下面是旧版基线，仅用于追溯。

### v3.1.0 交接基线（历史）

正式源码 `f6f4a4b72eeaa7aa4b9042c3defab27eec068d44`，正式产物 `02af85297473b76d6b8689a28626abb02fec728b`。1300 个单项、63 个聚合、3678 条规则、12287 份五端订阅。核对 [发布流程 #4](https://github.com/CGC0526/CGC-Rules/actions/runs/50428627019)、[v3.1.0 Release](https://github.com/CGC0526/CGC-Rules/releases/tag/v3.1.0) 与 [发布复审](docs/OPTIMIZATION-V31.md)。

先读 [当前正式验收及历史索引](docs/AUDIT.md)、[3.1 覆盖复核](docs/DEPTH-V31.md)、[架构变更](docs/V3.md)，以及 [维护](MAINTENANCE.md)、[发布](RELEASE.md)、[设计](DESIGN-STANDARD.md)。以发布记录中的源提交和产物提交为准，目录维护提交不改变订阅。核对 stable、标签和站点版本后再接手，确认只有一名写入者。

保留现有每日 04:17（北京时间）检查和周一复核。先查警告、来源与签名记录，再分批核查 411 项的业务范围。本阶段固定 1300 个独立项，先补深度、分类与 AI 调用，不追逐数量。更远目标须另行确认。同步复核聚合成员和优先级。保留人工例外、历史路径与所有者审批。禁止写入私人配置或图标库。设备结果须独立记录。

### 更早历史资料

见 [升级记录与接手条件](docs/V3.md)。下文为历史基线。

# DOT 接手说明 · 2.0.0（历史存档，不作为现用版本操作依据）

仓库仅提供独立外部网络规则订阅。用户自行指定策略。禁止处理、生成或同步私人配置，禁止对 CGC-Icons 写入。本文是交接包，不表示接收者已经启动或取得新权限。

## 第一轮接手

1. 读取 README、[验收报告](docs/AUDIT.md)、[设计](DESIGN-STANDARD.md)、[维护](MAINTENANCE.md)、[发布](RELEASE.md) 和 [兼容矩阵](docs/COMPATIBILITY.md)。检查 [PR #2](https://github.com/CGC0526/CGC-Rules/pull/2) 合并状态和最新 main。只保留一个仓库写入者。
2. 基准源码为 ff598544a778826cd137b5841ebe431d051d8f30，独立产物为 ebf54dc0ff6bc3c3ab19380eedfbac2d680d7f1d，验收分支 verified-2.0.0。manifest.json SHA-256 为 74b06695d400f8185a3fc44444d81e257c2f7587e1abbbaedeec48138bc38f10。后续如有更新，以最新已验证的 Release 和 stable 为准，勿盲目重置。构建后的性能改进通过字节一致性对照。
3. 在干净源码克隆内执行下列命令。最后一项需要 Linux amd64、curl、gzip 和本地 Unix socket。核对实际 stable 提交后用独立目录回读，勿拿带新生成时间的本地 manifest 直接比远端。

```sh
python build/compile.py
python tests/check.py
python tests/audit.py
python tests/independent.py
python tests/continuity.py
bash tests/core.sh
```

## 日常职责

- 每日北京时间 04:17 查看 Verify，重点检查归档、迁移、许可变化、空数据、突增突减、归属变化和来源不可用。已有 GitHub 调度，不要建立第二个并行写任务。无有效变化不提交。定时任务只能隔离试构建，不能自行批准新域名。
- 每周复核实际客户端版本和 TF 分发、业务变化、误伤、共享平台和链接。自动检查安排在 UTC 周日，即北京时间周一清晨。首次接手核对任务实际触发与运行日志。若发现相同上游持续异常，沿用已有跟踪记录。
- 可在账户授权内更新资料、补充证据、修正细分规则、提交 PR 并运行测试。重大语义调整、服务退出、链接删除和移动先由用户确认。发布工作流受仓库所有者控制。不要改写 Fixed、降低验收标准或擅自扩权。

## 变更操作

新增服务先为 sources/lock.json 添加文件和版本证据，审核真实用途，再改 rules/services.tsv、profiles 的标签、分组与顺序。不要按域名相似字符自动归类。误命中先在 tests/routes.json 或 overrides/protect.txt 固化反例，再收窄具体条件。用 tests/independent.py 穷举复核交叉。适配新客户端先查官方语义、更新独立解码和正反例，再扩展编译器。执行发布前后按 RELEASE.md 维护索引和站点。

保留翻译的两个精确域名、登录、金融支付、APNs、Emby 和学术分组。不得将私人策略放进规则。保留 PCDN 独立开关，禁止扩大至整站视频域名。使用新增服务前先确认有无共享租户。保护用户已有的 v1 入口。

## 尚待关闭

优先完善 [单规则覆盖表](docs/DEPTH.md)，逐项区分一个后缀足以覆盖与缺少接口的情形。确认 iOS 真机导入、DNS 行为、内存、网络命中及当前 TF。恶意域名必须具备合法来源、更新期限、误杀撤销和过期处置证据后才能上线。检查后续发布流程、故障恢复和实际定时周期。工作报告须分别列出已验证和待验证，严禁把 Linux 内核测试扩大为 iOS 实测。

## 4.2 来源核验

正式发布和维护统一遵循 [来源门禁](docs/SOURCE-GATE.md)。已锁输入与未来上游候选分离，按上一正式 Stable 对应的源码快照判断范围。仍须完整回归、所有者审批和公开地址验证。

DOT 接管后按 [每日来源告警](docs/ALERTS.md) 使用既有工作流工件跟踪未解除问题。首次正式调度后复核 30 天工件历史恢复，第二次确认跨日去重。不得因 PR 预览或候选测试通过而声称 Stable 已采用。

此前 PR #45 的候选阶段已结束，现行依据见本文顶部的正式推广记录。
