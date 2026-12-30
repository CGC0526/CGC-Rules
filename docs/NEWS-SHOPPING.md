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

## 第二阶段扩展候选（以 #62 已合并树为基线）

CGC 要求扩大到有可靠归属依据的主流海外新闻、宏观财经媒体与各主要国家消费者零售。保留旧两组和 #62 的 29 个成员；按现有 service ID 或明确限定新 service ID 继续追加，不追求固定数量。新源只登记第一方官网、母公司明确的新闻或零售网站、发行人法定披露；冻结来源复用只选已登记过的具体域，不更新来源锁。所有实际新增对象和 URL 以 rules/services.tsv、overrides/evidence.json、profiles/groups.json、tests/standalone.json 为准。

新闻补充原国际资讯 24 个现有独立服务；Nine News 仅 9news.com.au 与 www.9news.com.au，避免 Nine 集团根域；有独立证据的新新闻服务覆盖北美、英国、欧陆、东亚及南亚。Yahoo Finance、Sky News、Economic Times、Times of India、USA Today、Telegraph 与 Le Monde 使用精确具体主机；不加入 Yahoo 搜索/邮箱、Apple News/Google News、Dow Jones 企业数据、普通证券交易或金融平台。Markets-portals 保持独立；Morningstar、Investing、TradingView 的行情、产品与券商连接边界未裁定，不加入 News。NBC/ABC/CBS/Fox 新闻专用站独立于原影音集团站。法新社等原新闻服务不删除；美国主流国家媒体、加拿大及澳大利亚未能获得充分一手证据的部分媒体，保留待核。

购物扩展复用 Home Depot、Nordstrom、Whole Foods、Coupang、Ruten、Momo、PChome、Instacart；锁定 Shopee、IKEA、MUJI、Adidas、Ozon 的海外限定选项，排除国内 .cn 入口、开发域及共享平台。新购物品牌以经证实的国家消费者网站精确主机登记，36个另有官方同域跳转或直接首页证据的裸域亦精确登记，未确认的根域、同品牌其他国家站、通用 CDN/API、支付及防欺诈端点不推测；覆盖北美、欧洲、澳洲、南亚、东南亚、拉美、日本及韩国市场。AliExpress 与 Temu 作为海外消费站，不把任何中国本土淘宝/拼多多、阿里云公共平台纳入；Mercado Libre 只核证墨西哥、阿根廷、巴西消费网站，不加入 Mercado Pago；Lazada 仅六个正式国家消费网站。日本 Yahoo Shopping 只购物主机，不扩大 yahoo.co.jp。Amazon 原批准精确零售、商品图片及商品目录 API 全保留。其他共享域/路径义务与潜在 App 依赖需实机后续取证，不承诺所有 App 功能。

新增及重叠只容许明确的已知业务交集，按原顺序或新增精确项优先于父域，原所有 owner 相对排序不变；实际候选构建应确保除了 news 与 shopping-overseas 原路径（各 9 份客户端/格式）以外，已有所有客户端文件内容和身份不变。保留全部旧 ID、别名、固定来源、历史退役及现行发布门禁；五端推荐独立订阅及全量回归。未授权发布，不修改 Stable 或私人配置。
