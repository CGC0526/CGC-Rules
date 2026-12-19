# 来源与依赖审查

核对日期为 2026-12-18。[结构化清单](../sources/research.json) 含提交、归档标志、可读 README 与许可证对象及文档引用。引用线索不必然是构建依赖。未归档只代表可写状态，不保证近期活跃。未核清的授权一律不作为数据输入。

| 项目 | 采用的设计或风险 | 许可观察 |
|---|---|---|
| SukkaW/Surge | 域名与非 IP、IP 分流，规则依赖和国内地址资料分开 | AGPL-3 |
| blackmatrix7/ios_rule_script | 已归档，历史分类对照，附额外转载声明 | GPL-2 文件 |
| luestr/ShuntRules | 便捷导入，明确来自 blackmatrix7 | 独立许可待核 |
| luestr/ProxyResource | 导航与客户端入口，插件不引入 | CC BY-NC-SA |
| Loon0x00/LoonLiteRules | 部分引用 blackmatrix7，同源 | 待核 |
| Repcz/Tool | 多平台生成，聚合站点需追原始来源 | MIT |
| dler-io/Rules | 根 README 未读到，提交说明涉及跨端 Telegram 同步 | 待核 |
| ACL4SSR/ACL4SSR | 配置片段与转换器分工 | README 标 CC BY-SA 4.0 |
| Loyalsoldier/surge-rules | 依赖 v2ray-rules-dat 与多个国内列表 | GPL-3 |
| Loyalsoldier/clash-rules | 分类型 provider，相关派生列表不计独立交叉验证 | GPL-3 |
| xkww3n/Rules | 多端构建与定时生成 | MIT |
| QuixoticHeart/rule-set | 引用 Meta、AdRules、PCDN，另见地域声明 | GPL-3 文件，排除 |
| Aethersailor/Custom_OpenClash_Rules | 组合与 OpenClash 耦合，不能直接用作 iOS 语法 | 待核 |
| MetaCubeX/meta-rules-dat | 引用 Loyalsoldier、blackmatrix7，编译产物需区分版本 | GPL-3 |
| v2fly/domain-list-community | full 与后缀分离，选择已核对文件，不递归扩张 | MIT，选用 |
| v2fly/geoip | 地址数据库独立版本与许可 | CC BY-SA 4.0 |
| Loyalsoldier/v2ray-rules-dat | 上游聚合层，不重复计证据 | GPL-3 |
| Cats-Team/AdRules | 多格式及拦截分级，外部数据另审 | 自带许可文本 |
| privacy-protection-tools/anti-AD | 归一、去重、误杀反馈，引用多个过滤项目 | MIT 文件 |
| hagezi/dns-blocklists | 阶梯强度和专项分离 | GPL-3 |

## 实际数据路径

- [v2fly](https://github.com/v2fly/domain-list-community) 的 968 个 data 文件（3.0.0） → 人工选择器 → 服务 → 组合 → 五种客户端。原文保留 [MIT](../sources/LICENSE.v2fly)。include、属性与注释不自动扩入集合。@ads 仅作线索。来源锁记录每个原文件的 SHA-256。
- [Telegram](https://core.telegram.org/resources/cidr.txt) → 14 个公开网段事实 → telegram 与 social。未宣称官方发布页采用 MIT。只按公开的网络地址事实使用，不转载站点文案。
- [人工证据](../overrides/evidence.json) → 精确选择或已审核后缀。服务主机、官方说明、公开 RFC 证据强度不同，入口存在不能保证每个子域专属。原始链接保留以便复核。人工表、保护用例与源下载隔离。
- [逐条来源](https://raw.githubusercontent.com/CGC0526/CGC-Rules/stable/provenance.json) 和 [锁文件](../sources/lock.json)。源码 MIT 只覆盖自有代码。库内原始上游文件不等于已发布选择。

## 隔离与例外

PCDN 仅提供 pcdn.biliapi.net 这一可选调度主机。证据见 [社区讨论](https://github.com/privacy-protection-tools/anti-AD/issues/1121) 和 [公开归属线索](https://github.com/answerzx/bilibili-pcdn-rules/blob/main/bilibili-pcdn.list)。两项可能同源。mcdn.bilivideo.cn 下有[弹幕误拦风险](https://github.com/privacy-protection-tools/anti-AD/issues/941)，不把该父域放入 PCDN。恶意域名需要新鲜时间戳、可再分发的威胁来源、过期复核和错误撤销机制。未核规则不生成空文件。共享云根、短期 IOC、泛关键词、未核实的 Emby 私服与整站白名单排除。Google 共享接口独立，认证与支付优先，214 项父子关系见 profiles/overlaps.json。存在重叠的聚合和单项不得重复加载。

## 2.0 选择依据

从固定提交文件中按服务和品牌筛选候选，排除未审核的 include、正则及标记为广告、跟踪的行，再按用途显式补充与缩窄。候选筛选使用过名称相符等启发式条件。来源文件成员校验能证明上游分类，不能独立证明今天所有子域的所有权和业务用途。人工主机中有些只登记服务入口。请优先复核回报异常、覆盖单薄与共享基础设施类别。原始数据、实际选择表、人工键和保护集全部可分开审阅。

## 独立大型过滤数据

[HaGeZi Multi LIGHT](HAGEZI-LIGHT.md)：GPL-3.0 原文随数据和转换产物发布，保留上游完整快照及声明。自有编译工具 MIT；不将第三方数据改标为 MIT。

[Sukka IP 原生专项](SUKKA-IP.md)：AGPL-3.0 原始规则与出处单独保留，不覆盖自有 MIT 代码。

[上游原生兼容订阅与依赖链](COMPAT-INGEST.md)：独立锁定第三方原始数据与适用许可，不并入 CGC 自有 MIT 数据。
