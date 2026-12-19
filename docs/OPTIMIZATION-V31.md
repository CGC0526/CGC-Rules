# 3.1 发布前优化验收（历史证据）

下文为发布前复审记录；v3.1.0 已正式发布，现用状态及签名流程见 [正式验收](AUDIT.md)。原候选措辞仅说明当时审核边界。

以正式 v3.0.0（产物 122060b62031ee6ba3d40b7be221f54ece21aaea）与 1300 项初稿（源码 8c064fb77c190e143b20e07842511e187f55c0f2）交叉复审。正式发布仍需所有者批准当时最新 main。候选不代表线上 Stable 已更新。

## 规则覆盖及边界

- 1300 独立服务，63 聚合包，3678 条有效规则，12287 份订阅、36 份 AI 索引文件；共 12328 个清单条目。相比正式版本净增加 189 条匹配（新增 193，精确转后缀 4），不删除现有服务、历史订阅路径或人工例外。相比 1300 项初稿净增 38 条。
- Apple：按官方企业网络文档补 Apple Intelligence 专属 cp4.cloudflare.com、Apple 通用 app-site-association.networking.apple。通用 Cloudflare 与既有 Siri、地图例外不扩大。
- Microsoft：官方 Microsoft 365 网络清单核实统一 cloud.microsoft、static.microsoft、usercontent.microsoft、mx.microsoft、svc.ms；补 Outlook、OneDrive、SharePoint 专属入口。Teams 的 teams.cloud.microsoft、teams.microsoft.com 从精确匹配升级为官方列出的完整后缀。SharePoint 在 Akamai 之前匹配专属 SPOP 主机，不转移其他 Akamai 流量。
- Google：官方 Drive 与 Sites 网络要求确认 googledrive.com、专属导出主机，以及 drive.google.com、docs.google.com 后缀。后两项替换旧精确匹配，继续涵盖旧主机；共享 googleusercontent 或通用账号不扩大。
- OpenAI：官方网络要求中补精确 cdn.openaimerge.com；不自动合并第三方身份、支付、Cloudflare 通用域及可选统计入口。
- MiniMax、智谱、千问：补第一方文档明确的 API、平台入口和 Model Studio 区域、试用及套餐精确接口；百炼作为共享 AI 推理平台需审查策略归属，不宣称所有流量均为千问。不纳入其他租户或整个共享云域。
- 中国农业银行、企查查、虎牙、hCaptcha、ProtonVPN：补第一方已证实专属入口。Dropbox 补官方品牌域与专属 S3、Zendesk 主机；不扩大 AWS 或 Zendesk 通用域。
- 完整来源 URL、版本、原锁定源引用和范围说明见 overrides/evidence.json；新增正反例与相交优先级见 tests/routes.json、profiles/overlaps.json。四个精确转后缀仍属于范围扩张，正式发布需所有者复核。

411 个原单规则项逐项分诊：22 个加强、16 个第一方确认维持、14 个保护型精确边界、86 个锁定源无未覆盖显式候选、125 个锁定源候选需进一步证据、148 个人工来源待持续业务深度复核。全候选 476 个单规则项（462 后缀、14 精确）；单后缀已包含该域全部子域，既不能简单等于覆盖不全，也不能等于真实设备全业务验收。

## 目录、AI 和维护

- 保留全部 62 原组合，增 fitness-wellness（Keep、Technogym）；补 GoFundMe、SoftEther 分类关系。SpaceX、GrowingIO 等独立业务按实际类别处理，不强行放进无关组合。
- 所有独立服务建立明确主分类与有序分类派生；AI 索引公开风险原因、匹配边界、角色依据和设备待测状态。聚合包继承成员风险；共享身份、公共云、CDN、金融支付、安全与策略敏感类不建议 AI 无审核套用。
- 分清普通优先级数值变动和实际相对顺序变动；仍对范围扩张、转移、真实交叉优先级、聚合变更报告风险。
- 原定时工作流内加入人工来源分片健康巡检、关键第一方网络文档锚点每日监测；不新建重复工作流，不依据网络失败自动删除或扩大规则。试跑观察到可达、重定向、限流/阻断、404 和 503 等；这些只是引用健康证据，不能单凭状态判定业务失效。
- 修复在线发布元数据失败时无法回退本地目录；先读取经校验的 IndexedDB 缓存、兼容旧 localStorage；损坏缓存、版本错位不能替换完整数据。网站生成流程完整校验 AI 文件哈希，发布对应版本的 AI 静态镜像，发布元数据最后更新。GitHub 订阅独立镜像托管仍待具备条件。
- README 医学影像示例指向正确组合。主线候选与正式 Stable 明确区分。

## 验收范围

源码端重新编译并执行语法、优先级、AI 索引、独立审计、续存、发布审批、来源巡检与网站回退测试；候选 PR 必须通过五端构建和 mihomo 核心加载验证，正式发布后才进行 Stable/Fixed 全量回读、签名和网站公开快照对齐。iOS 真机流量、全部服务设备端业务行为和独立备用托管尚无实证，保持待测，不将静态测试等同真机测试。
