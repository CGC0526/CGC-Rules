# 海外新闻与海淘独立组合（候选）
 
本轮仅新增独立选择器与组合，不改任何既有业务规则字节、兼容路径或历史退役。正式发布及客户端配置仍需另行批准。规则只负责匹配，选择固定节点、地区、代理策略和实际顺序由引用者决定。

## 入口与范围

| ID | 描述 | 组合成员 | 选择器 |
|---|---|---:|---:|
| news | 海外新闻与宏观财经媒体（非新闻平台、非交易） | 14 | 39 |
| shopping-overseas | 海外购物与海淘（非国内购物专用站、非公共云或支付平台） | 15 | 83 |

候选生成路径（合格正式 Stable 后才由配置引用）：

- Surge: `Surge/combined/news.list`、`Surge/combined/shopping-overseas.list`
- Loon: `Loon/combined/news.list`、`Loon/combined/shopping-overseas.list`
- Shadowrocket: `Shadowrocket/combined/news.list`、`Shadowrocket/combined/shopping-overseas.list`
- Stash: `Stash/classical/news.yaml`、`Stash/classical/shopping-overseas.yaml`
- Mihomo: `mihomo/classical/news.yaml`、`mihomo/classical/shopping-overseas.yaml`

纯域名推荐格式仍由统一生成清单决定，不能同时堆叠同一 ID 的其他格式。现有 shopping（50 个成员、209 条规则，含国内业务）及 news-intl（48 个成员、117 条规则，含广义资讯）拥有已发布路径，**不能将原 shopping.list 改指向新范围**。同时保留单项 Apple News、Google News、Economist 和旧组合；合理跨集重叠不减掉任何既有覆盖。Bilibili 与国内影音规则未动。

## 来源与边界

- News：复用 Bloomberg、Reuters、WSJ、FT、Economist、NYTimes、BBC、CNN、CNBC、AP、The Guardian、Nikkei（覆盖 Asia）、SCMP 已审核的独立服务。Washington Post 是新服务，第一方 [公司介绍](https://corporate.washingtonpost.com/about) 和 [编辑部介绍](https://www.washingtonpost.com/discussions/2021/01/01/about-the-post/) 证实品牌根域；只接受该专属域。News 不纳入 Apple News、Google News、交易所、金融支付或全球兜底。BBC 等复用既有媒体根域，同一域名的网页路径或媒体内容无法由域名规则区分；存在其他同域策略时，明确的专项规则置前，按需要选用。
- Shopping：eBay、Target、Costco、Newegg 复用整份已审核服务。Walmart、BestBuy、Rakuten、Farfetch 截取原冻结 v2fly 文件的已选海外零售选择器，保留老服务全量；排除原集合的中国专用根域、Walmart Pharmacy、Rakuten TV。Rakuten Shopping 不覆盖独立信用卡/银行根域。
- Amazon：独立精确域名组，依据官方 [地区目录](https://affiliate-program.amazon.com/creatorsapi/docs/en-us/locale-reference) 和 [请求参数](https://affiliate-program.amazon.com/creatorsapi/docs/en-us/concepts/common-request-headers-and-parameters) 所列 22 个地区商城（根域和 `www`），以及 [商品图片](https://affiliate-program.amazon.com/creatorsapi/docs/en-us/api-reference/resources/images) 的 `m.media-amazon.com`、[目录接口](https://affiliate-program.amazon.com/creatorsapi/docs/en-us/get-started/using-curl) 的 `creatorsapi.amazon`。全部精确，不把无证子域、Amazon 中国、`pay.amazon.com`、通用鉴权 `api.amazon.com`、`amazonpay.com`、AWS、公共 CDN 或广告平台吸入。Amazon 同一官网内购买/登录路径无法由域名规则区分；购物 App 未知主机需未来日志单独证明。
- 新增六份零售品牌域：第一方来源 [iHerb](https://www.iherb.com/info/about/)、[B&H](https://www.bhphotovideo.com/explora/about-us)、[Mercari](https://about.mercari.com/en/about/)、[Mercari 日本](https://static.jp.mercari.com/welcome)、[SSENSE](https://www.ssense.com/en-gb/customer-service/about-us)、[StockX](https://stockx.com/about/how-it-works/)、[Sephora](https://www.sephora.com/beauty/about-us)。只登记证据支持的品牌根域，不猜第三方 CDN、API、购物车、独立支付或防欺诈服务。
- 固定 v2fly 输入、来源锁和许可不变。新手工参考在 overrides/evidence.json；四个锁定零售子集的条目仍逐条受原源文件限制。33 个新增单项交叉均是已知重复或精确选择器与原广义服务的交叉；原 511 个交叉及原单项相对优先顺序完整保留。
- 用户配置中需要独立 News 和 Shopping 策略时，应在 Global/海外兜底等宽集合之前加载相应新 ID；若同配置加载既有 news-intl、shopping 宽集合，且策略不同，应将更专用组置前。Apple News、Google News、独立支付及已批准精确业务的原有优先级不改变。两新组均不是支付安全保障，不保证所有 App 登录、支付或购买流程，未进行私有配置、设备或购物交易。

## 验收与回退

- 锁定源码基线 f143b4b0f3e97f711446e219ec5d65f0cd597399；旧 Stable 为 v5.0.0。候选构建比较旧 15,284 条客户端/别名路径，内容及身份不变，保留旧 1,690 个 ID、300 历史退役记录；新增 12 个独立服务和 2 个组合，预期 126 条新输出路径。正式发布版本号不在本候选中改动。
- tests/standalone.json 覆盖每组及新独立服务的正反例，tests/check.py 的独立解码验证五端格式、组合优先级、旧集合仍独立、Payment/AWS/Apple&Google News 不被新集合覆盖；全量 CI 仍需运行。数据仅证明所述匹配范围，不代表线上实机或完整业务覆盖。
- 尚未发布；未经 CGC 批准不合并、不推广、不改变客户端配置。未来若需回退，按现行正向恢复契约，不直接回指丢失新订阅的老版本。
