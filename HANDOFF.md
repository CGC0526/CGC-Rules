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

1. 正式发布工程复核已通过，旧验收证据复用。网站生成器 [PR #52](https://github.com/CGC0526/CGC-Rules/pull/52) 已合并，其修复不绑定新规则发布；维护网站须独立复核精确覆盖、五端地址、主题布局、图标、备用快照与 CI。备用快照不等于 Stable 失效。
2. 真实配置验收与五端工程测试分开。Loon 独立隔离仍为 0/9：global-plus、mainland-regional、media-cn-expanded、overseas-regional、government-cn、samsclub-cn、yonghui、teld、tencent-meeting-cn。只有分别加载单一 provider 的真实证据才能增加通过数；完整配置加载、静态验收及 Linux 模拟均不替代。禁止为了验证而擅自重启、切换或修改使用中的私人 VPN。
3. Mihomo 初始化阶段存在真实连接丢失风险；所有者已明确接受。测试就绪夹具修订并非内核修复；保留首次失败日志、22 份内核验收及十轮就绪后 280/280 探针记录。
4. 保留既有 GitHub upstream、health 与周审，核验 5.0 后首次实际触发、来源锁、跨日告警与自动构建结果。见 [维护](MAINTENANCE.md)、[来源门禁](docs/SOURCE-GATE.md)、[告警处置](docs/ALERTS.md)。计划时间不等同实跑；禁止重复建设自动化。
5. 一次只允许一名写入者操作同一候选分支。日常可只读审计、复现、独立测试、建立隔离候选和草稿 PR；未经所有者另行批准，不直接推 main、不合并、不发布、不切 Stable、不修改历史 Fixed、不退役/恢复退役订阅、不改变总体架构或降低任何验收标准。5.0 发布许可不延续到后续发布。不将任何私人配置、图标变更、令牌及其他凭据写入本仓库，不写入 CGC-Icons。
6. 规则治理、两套告警口径及每日操作集中在 [MAINTENANCE](MAINTENANCE.md)；现行来源门禁、审批与恢复分别见 [SOURCE-GATE](docs/SOURCE-GATE.md)、[PROMOTION](docs/PROMOTION.md)、[RELEASE](RELEASE.md)。

## 5.0 Beta 与历史恢复参考

| 仅历史用途 | 固定提交 |
|---|---|
| archive/5.0-device-test-03668e5 | `3e15b03b788c7f562ac2c81394e2d7099d4cb9f7` |
| archive/5.0-r3-device-test-03668e5 | `7f37b769189b4950716d42c4ef3dbd4681bb7ad3` |
| archive/5.0-r3-device-test-e18-f1ead11 | `56613e930ed9f8c492a70cb6b3c6f5cfb792f67d` |
| verified-4.2.0 | `b2abe38d65c79947e215747bff21b951acb7486c` |

保留原完整 SHA 及档案引用，不再将 Beta 分支用作日常入口，不维护其规则内容，不删除用户私人 Beta 备份。5.0 增加的 54 条订阅路径必须保留；禁止直接回指旧 Stable 丢失新入口。恢复演练仅为非可部署规则字节契约，真正恢复需独立、更高版本候选和正式审批，详见 [RC 恢复契约](docs/RC-PREFLIGHT.md)。

## 维护入口与历史证据

当前操作以 [维护](MAINTENANCE.md)、[设计标准](DESIGN-STANDARD.md)、[架构](ARCHITECTURE.md)、[验收标准](docs/ACCEPTANCE.md)、[兼容矩阵](docs/COMPATIBILITY.md) 为准。历史接管、原始回执及旧版操作记录见 [历史交接档案](docs/HANDOFF-HISTORY.md) 与 [正式验收历史索引](docs/AUDIT.md)。旧版仅作追溯，历史命令和统计不覆盖本页当前基线；保留所列原始 SHA、链接、审批及迁移证据。
