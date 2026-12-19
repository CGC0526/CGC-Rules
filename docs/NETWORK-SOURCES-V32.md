# 3.2 网络地址专项候选

现有订阅和用户既有策略不动。以下新增独立文件不默认并入任何现有服务或聚合。

| 永久 ID | 数据范围 |
| --- | --- |
| cn-bgp-ip | 5452 个 IPv4/IPv6 前缀，gaoyifan 项目的中国 BGP 分类快照；并非物理地理定位，也不代替未宣告 RIR 补充集合 |
| twitter-ip-selected | 11 个 IPv4/IPv6 前缀（8 IPv4、3 IPv6）：成熟公开列表与现时路由观测、RIR 登记相符；其余未达到同一证据标准，不纳入 |
| netflix-ip-selected | 120 个成熟公开列表前缀，经 AS2906 当前路由覆盖比对；不保证排他所属；两段 9.x 地址登记待核先排除 |
| chatgpt-voice-ip | OpenAI 官方 859 个语音目标 IPv4 地址，语音范围仅限官方说明的用途；不是全部 AI 或全部 ChatGPT IP |

来源原文、固定版本、逐文件 SHA-256、选入清单及许可位于 [network-lock.json](../sources/network-lock.json)。独立数据每日只读检查，发现变化后候选需审查，不自动覆盖 Stable。

- [gaoyifan/china-operator-ip](https://github.com/gaoyifan/china-operator-ip) 中国 BGP 前缀沿用其 MIT 许可，完整许可随产物分发。
- [Loyalsoldier/geoip](https://github.com/Loyalsoldier/geoip) 的 X、Netflix 两项网络数据及其独立衍生订阅按 CC BY-SA 4.0 分发，以该数据项目为来源并保留许可；包括 MaxMind 创建的 GeoLite2 数据，见 https://www.maxmind.com 。不将这两项数据改标为 MIT，不引入其 GPL 程序。
- [OpenAI 官方 ChatGPT 网络建议](https://help.openai.com/en/articles/9247338-network-recommendations-for-chatgpt-errors-on-web-and-apps) 与公开 voice JSON 为语音目的地址事实。未声称第三方原始内容采用 MIT。
- RIPEstat 路由观测及 RIR RDAP 仅做独立核查，不转载其数据库或原始查询响应，不纳入构建输入。

CI 的网络重叠检测改为区间包含算法；独立参考仍穷举全部同族网络对、全部域名对，使用独立整数边界，不降低重叠校核。混合类型无需比较，因为其定义域不同。IP-only 不应提供空的域名文件。实际分流与 iOS 真机仍待测试。

本轮同时新增选定广告/追踪精确端点、独立可选增强包，国内外 CDN 厂商精选。新过滤包仍经既有保护集；不是 HaGeZi 全量广告列表，CDN 归属也不代表租户所在地。恶意 IP 与大规模拦截必须另做许可、时效和误杀审查。

## 海外/大陆域名候选兜底

新增两个独立聚合 `mainland-reviewed-expanded` 与 `global-reviewed-expanded`。来源是同一 MIT 固定版本的 geolocation 分类树：只引用已经验收的母库服务，不自动引入任何上游域名。每项记录精确的无属性 include 路径；排除双方同时收录、类别不明、专用网络、共享基础设施及需单独策略的部分关键业务。两组均保留 AI 调用审核标志，不等同全网、地理定位或自动直连/代理。不得同时引用旧聚合和新聚合重复成员。

## 第三阶段：用途明确的端点

新增厂商广告精确主机及 Mozilla 诊断选项，逐行选择上游 `@ads`、`@telemetry` 标记中的明确端点；保持 DOMAIN 精确语义并排除已有重复，不将营销站、广告后台、共享父域或无属性域名扩成拦截规则。新增 `ads-vendor-reviewed`、`tracking-vendor-reviewed` 可选聚合，均运行既有误伤保护集。不是全量 DNS 广告库。

下载专项按已核实的游戏厂商、Google 大陆下载、Apple/Windows 系统更新和微软共享交付端点分组。国内游戏扩大组合可能同时覆盖其他微软下载，不能冒充仅游戏的旧列表。一般下载识别涉及具体业务、共享 CDN 和请求路径，无法单凭通用域名可靠区分。

发布流程同时执行网络锁、地域分类路径测试，并以严格源漂移门槛检查实时网络来源与许可。源文件更改、撤回、不可用或许可变化将阻止候选提升，保留既有 Stable；每日巡检仍只报告，不自行更改。

尚不能从本规则库完全替代的大型广告列表和恶意 IP 需要另一层数据治理。HaGeZi 原始大规模数据采用 GPL-3.0，不能改标 MIT；如采用，应明确独立数据许可、可追溯出处、独立构建与全量误伤测试。Spamhaus DROP 免费使用条件并非普遍再分发授权；不复制其数据作为自有列表。恶意地址需能每日核验时效和撤回，不能把归档 IP 或网络监测数据直接当作恶意名单。

## 第五阶段：独立 DNS 异常应答地址

`dns-bogus-ip` 使用 [felixonmars/dnsmasq-china-list](https://github.com/felixonmars/dnsmasq-china-list) 的固定版 `bogus-nxdomain.china.conf`，许可 WTFPL-2.0 原文随产物。165 个公开唯一地址（163 IPv4、2 IPv6），均可在 2026-12-17 更新的 Sukka [IP 拒绝表](https://ruleset.skk.moe/List/ip/reject.conf) 覆盖范围中交叉核验，但只从原始可授权数据源读取，保持单主机范围及 DNS 解析语义。原始条目不是普遍恶意 IP；可能随地址再分配失效。默认不启用，禁止合入通用地域规则。128 个与中国 BGP 网段交叉，作为可选精确匹配列于更宽网络之前；其他规则和聚合不动。禁止将这一专项当成 Sukka 780 条混合列表的等义替代。

Sukka 原表包含 763 IPv4 CIDR、2 IPv6 CIDR、15 ASN；42 条带 no-resolve，3 条非全球可路由网段，另有多源广告及僵尸网络数据。完整上游授权未核清；例如 [Binary Defense 原始数据条款](https://binarydefense.com/banlist.txt) 限制商业使用，[botnet-filter](https://github.com/curbengh/botnet-filter) 仅是多源聚合，并不单独证明全部第三方许可。后续完整公开分发已确认，故另建原生包，保留 AGPL 来源声明及实际适用许可，不剥除 ASN 或解析选项、不使用过去地址作为实时威胁证据。五端设备验证仍待测。
