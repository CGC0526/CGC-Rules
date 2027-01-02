# CGC-Rules 全类别覆盖审查｜2027-01-02

基线：main `463ea1a7d7ef500dc1d2c35397fe1d6c72893043`；统一草稿 #74；本报告用于候选，不是正式 Stable 发布记录。

## 全量覆盖结构审查

- 98 个分类全部枚举，86 个组合规则集；现有单项/专项/组合 ID 均保留。
- 27 个新增独立服务 ID + 1 个国内公用事业组合；共新增 146 条核心归属记录（109 精确域、37 经审专属后缀，141 个唯一 selector），没有删除核心记录。
- 24 条新增地区精确兜底（相对基线），已有地区准入机制不变。
- 1,781→1,809 ID；16,268→16,520 清单路径（新增 252、删除 0）；300 条历史退役不变。
- 共 51 个核心 owner 新增规则，重点为 AI/开发、日用服务、金融、学术、语音、健康运动、车辆、导航、政务、公共事业及创意工具。
- 国内 curated/地区兜底 absent 3（门槛≤4）；海外 absent 116（门槛≤118）。全部为已生成产物静态覆盖检查。
- 对 8 个不属于 gov.cn 的考试服务，仅明确收入 government-cn 独立订阅；原有 R3 gov.cn 来源在后置阶段才进入区域库，前置独立区域补充校验拒绝该锚点，保留首次失败并撤回该处地区准入，未更改门禁；不将其标为区域兜底通过。
- 新服务依据第一方官方网站/官方文档，使用品牌专属根或已确认精确域，不声称动态 App 私有 API 全部覆盖；缺少实机、共用 CDN、遥测、广告、无法确认归属的候选继续区分。

## 分类矩阵

每一行均从候选真实清单、发现索引和组合成员重新计算。primary 为主分类 ID 数，成员数为组合现有成员；多个类别合理重叠，数字不能跨行相加。来源候选是锁定上游与本地选取差异中排除显式广告/遥测标签后仍未覆盖的唯一选择器，包含合理排除与其他 owner，不等同真实缺口。新增/补强栏目表示已验证的仓库记录，不是实际业务可用性的保证。无新增项的类别仍参与全量清单、组合与五端测试，后续保留来源深度和新服务核验队列。

| 分类 | 主分类 IDs | 组合成员 | 新 ID | 补强成员 | 新核心记录 | 单选择器待深核 | 源候选待甄别 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 学术 (`academic`) | 1 | 4 | 0 | 2 | 5 | 0 | 183 |
| 增强广告专项 (`ad-extended`) | 12 | 15 | 0 | 0 | 0 | 8 | 1394 |
| 广告专用主机增强精选 (`ads-reviewed-plus`) | 2 | 16 | 0 | 0 | 0 | 8 | 1497 |
| 厂商广告精确端点精选 (`ads-vendor-reviewed`) | 13 | 28 | 0 | 0 | 0 | 10 | 2249 |
| 航天科技 (`aerospace`) | 1 | 0 | 0 | 0 | 0 | 1 | 1 |
| 人工智能 (`ai`) | 1 | 4 | 0 | 0 | 0 | 0 | 61 |
| AI 工具及平台 (`ai-tools`) | 64 | 65 | 0 | 2 | 13 | 28 | 127 |
| 航空公司 (`airlines`) | 18 | 17 | 0 | 0 | 0 | 15 | 33 |
| 数据分析平台 (`analytics`) | 1 | 0 | 0 | 0 | 0 | 0 | 3 |
| 苹果大陆端点精选 (`apple-cn-selected`) | 3 | 2 | 0 | 0 | 0 | 0 | 852 |
| 苹果生态 (`apple-family`) | 16 | 21 | 0 | 0 | 0 | 3 | 1625 |
| 苹果组合 (`apple-suite`) | 1 | 4 | 0 | 0 | 0 | 0 | 63 |
| 音乐播客 (`audio`) | 19 | 19 | 0 | 0 | 0 | 5 | 56 |
| 汽车服务 (`automotive`) | 21 | 20 | 9 | 9 | 13 | 10 | 820 |
| 国内银行 (`banks-cn`) | 25 | 24 | 0 | 2 | 2 | 17 | 126 |
| 美国银行与信用卡 (`banks-us`) | 10 | 9 | 0 | 0 | 0 | 9 | 0 |
| 基础拦截 (`basic`) | 4 | 3 | 0 | 0 | 0 | 1 | 683 |
| 大型独立过滤包 (`bulk-filter`) | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| 字节跳动国内业务精选 (`bytedance-services`) | 9 | 10 | 0 | 1 | 2 | 0 | 789 |
| 国内CDN厂商精选 (`cdn-cn-selected`) | 1 | 6 | 0 | 0 | 0 | 1 | 62 |
| 境外CDN厂商精选 (`cdn-global-selected`) | 1 | 7 | 0 | 0 | 0 | 0 | 133 |
| 内容分发 (`cdn-platform`) | 17 | 16 | 0 | 0 | 0 | 2 | 200 |
| 云存储 (`cloud`) | 1 | 3 | 0 | 0 | 0 | 0 | 49 |
| 云服务 (`cloud-host`) | 34 | 35 | 0 | 1 | 2 | 8 | 1240 |
| 中文社区 (`cn-social`) | 32 | 32 | 0 | 0 | 0 | 8 | 160 |
| 国内影音 (`cn-video`) | 1 | 22 | 0 | 0 | 0 | 2 | 189 |
| 创意设计 (`creative`) | 30 | 42 | 0 | 1 | 22 | 16 | 720 |
| 数字资产服务精选 (`crypto-services`) | 16 | 15 | 0 | 0 | 0 | 10 | 168 |
| 开发工具 (`devtools`) | 74 | 81 | 0 | 2 | 3 | 26 | 169 |
| DNS 安全专项 (`dns-security-special`) | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| 大陆游戏与厂商下载精选 (`download-cn-selected`) | 4 | 4 | 0 | 0 | 0 | 0 | 1626 |
| 厂商软件下载端点精选 (`download-vendor-selected`) | 3 | 8 | 0 | 0 | 0 | 1 | 2235 |
| 教育科研 (`education`) | 49 | 58 | 0 | 2 | 5 | 20 | 456 |
| 邮箱 (`email`) | 1 | 3 | 0 | 0 | 0 | 1 | 590 |
| 增强拦截 (`enhanced`) | 3 | 5 | 0 | 0 | 0 | 1 | 683 |
| PCDN 拦截专项 (`filter-special`) | 2 | 0 | 0 | 0 | 0 | 1 | 0 |
| 运动健身 (`fitness-wellness`) | 17 | 16 | 14 | 14 | 17 | 13 | 9 |
| 游戏 (`game`) | 1 | 4 | 0 | 1 | 1 | 0 | 191 |
| 国内游戏与共享交付端点精选 (`game-download-cn-expanded`) | 2 | 3 | 0 | 0 | 0 | 1 | 820 |
| 国内游戏 (`gaming-cn`) | 22 | 22 | 0 | 0 | 0 | 9 | 231 |
| 游戏平台 (`gaming-games`) | 57 | 56 | 0 | 1 | 1 | 8 | 703 |
| 海外精选 (`global`) | 1 | 3 | 0 | 1 | 1 | 0 | 146 |
| 海外业务上游分类精选 (`global-reviewed-expanded`) | 1 | 506 | 0 | 10 | 54 | 131 | 7628 |
| 谷歌生态 (`google-family`) | 20 | 27 | 0 | 0 | 0 | 4 | 827 |
| 谷歌组合 (`google-suite`) | 1 | 6 | 0 | 0 | 0 | 1 | 800 |
| 中国政务服务 (`government-services`) | 1 | 0 | 0 | 1 | 16 | 0 | 0 |
| 设备厂商 (`hardware`) | 43 | 42 | 0 | 0 | 0 | 5 | 1410 |
| 共享身份认证 (`identity-shared`) | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| 智能家居 (`iot`) | 24 | 23 | 0 | 1 | 1 | 14 | 37 |
| 局域网专项 (`lan-local`) | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| 物流快递 (`logistics`) | 20 | 19 | 0 | 0 | 0 | 9 | 143 |
| 电子邮件 (`mail-more`) | 12 | 11 | 0 | 1 | 1 | 3 | 613 |
| 国内精选 (`mainland`) | 1 | 6 | 0 | 0 | 0 | 0 | 582 |
| 大陆业务上游分类精选 (`mainland-reviewed-expanded`) | 1 | 151 | 0 | 1 | 5 | 47 | 903 |
| 经济数据与金融机构官网 (`markets-portals`) | 36 | 35 | 0 | 0 | 0 | 14 | 0 |
| 医学机构与数据库官网 (`med-portals`) | 35 | 34 | 0 | 0 | 0 | 23 | 0 |
| 国内媒体 (`media-cn`) | 1 | 3 | 0 | 0 | 0 | 0 | 73 |
| 国内影音服务精选 (`media-cn-expanded`) | 25 | 24 | 0 | 0 | 0 | 2 | 531 |
| 海外媒体 (`media-global`) | 2 | 7 | 0 | 0 | 0 | 0 | 411 |
| 医学影像与放射学 (`medical-imaging`) | 18 | 17 | 0 | 0 | 0 | 14 | 0 |
| 医学健康与临床 (`medicine`) | 27 | 42 | 0 | 0 | 0 | 34 | 172 |
| 通讯社交 (`messaging`) | 33 | 32 | 0 | 0 | 0 | 5 | 796 |
| 微软组合 (`microsoft-suite`) | 1 | 3 | 0 | 0 | 0 | 0 | 0 |
| 微软生态 (`ms-family`) | 11 | 20 | 0 | 2 | 9 | 0 | 671 |
| 原生网络安全专项 (`native-security-filter`) | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| 网络服务 (`network`) | 23 | 30 | 0 | 0 | 0 | 15 | 67 |
| 网络地址专项 (`network-ip-special`) | 4 | 0 | 0 | 0 | 0 | 0 | 0 |
| 虚拟组网 (`network-overlay`) | 4 | 3 | 0 | 0 | 0 | 2 | 1 |
| 海外新闻与宏观财经 (`news`) | 38 | 74 | 0 | 2 | 4 | 48 | 263 |
| 中文资讯 (`news-cn`) | 11 | 12 | 0 | 0 | 0 | 4 | 106 |
| 国际资讯 (`news-intl`) | 48 | 48 | 0 | 2 | 4 | 16 | 289 |
| 办公协作 (`office-tools`) | 66 | 69 | 0 | 3 | 7 | 32 | 188 |
| 支付 (`payment`) | 1 | 3 | 0 | 0 | 0 | 1 | 517 |
| 金融支付 (`payments`) | 49 | 82 | 0 | 3 | 8 | 49 | 1116 |
| 隐私追踪 (`privacy`) | 4 | 4 | 0 | 0 | 0 | 2 | 656 |
| 国际组织与公共科研文化官网 (`public-portals`) | 26 | 25 | 0 | 0 | 0 | 20 | 0 |
| 阅读出版 (`reading`) | 24 | 24 | 0 | 0 | 0 | 13 | 184 |
| 资料查询 (`reference`) | 16 | 15 | 0 | 0 | 0 | 7 | 24 |
| 地区规则与兜底 (`regional-fallback`) | 3 | 0 | 0 | 0 | 0 | 0 | 0 |
| 科研文献 (`research`) | 36 | 40 | 0 | 2 | 5 | 27 | 259 |
| 搜索服务 (`search`) | 12 | 15 | 0 | 0 | 0 | 7 | 380 |
| 安全与证书 (`security-tools`) | 40 | 40 | 0 | 0 | 0 | 4 | 327 |
| 电商购物 (`shopping`) | 51 | 50 | 0 | 2 | 21 | 12 | 1602 |
| 海外购物与海淘 (`shopping-overseas`) | 53 | 64 | 0 | 2 | 21 | 12 | 713 |
| 社交 (`social`) | 9 | 16 | 0 | 0 | 0 | 2 | 608 |
| 存储与传输 (`storage`) | 20 | 19 | 0 | 0 | 0 | 3 | 124 |
| 美国流媒体服务精选 (`stream-us-selected`) | 21 | 20 | 0 | 0 | 0 | 7 | 620 |
| 海外影音 (`streaming`) | 37 | 55 | 0 | 0 | 0 | 18 | 942 |
| 操作系统 (`systems`) | 30 | 30 | 0 | 0 | 0 | 10 | 112 |
| 通信运营商 (`telecom`) | 40 | 39 | 0 | 0 | 0 | 23 | 280 |
| 追踪统计增强精选 (`tracking-reviewed-plus`) | 2 | 5 | 0 | 0 | 0 | 2 | 760 |
| 厂商统计与诊断精选 (`tracking-vendor-reviewed`) | 2 | 6 | 0 | 0 | 0 | 2 | 816 |
| 出行生活 (`travel`) | 44 | 60 | 2 | 3 | 3 | 34 | 208 |
| 高校官网 (`uni-portals`) | 80 | 79 | 0 | 0 | 0 | 73 | 0 |
| 上游原生兼容订阅 (`upstream-compatible`) | 82 | 0 | 0 | 0 | 0 | 0 | 0 |
| 国内公用事业 (`utilities-cn`) | 3 | 2 | 2 | 2 | 4 | 1 | 0 |
| 商业VPN服务 (`vpn-services`) | 8 | 7 | 0 | 0 | 0 | 5 | 0 |
| 招聘与企业 (`work-cn`) | 14 | 13 | 0 | 0 | 0 | 6 | 58 |

## 证据纪律

- 完整规则归属证据在 overrides/evidence.json 和 overrides/exact-additions.json。新独立服务均登记网站或官方接口证据，website-entry-only 标为需进一步验证。
- 不应用全局去重、不推广所有未选上游候选；历史路径、退役、策略优先级、既有核心行保持。
- 候选本地/CI 实际测试与发布授权另行登记；本报告不冒充 GitHub CI 或 Loon/Surge 真机测试。


## 独立复核与第二轮全类别扩展（在原候选之上，非发布）

- 固定父提交 `48ba47f69204effcc07712b1cd3b7d89cc2a9f36`，Git tree `843ae1249eb5d00d1296dc9cc0007856b74732ae`；原 Verify 53270501205 双 job 成功，不可代替本轮 CI。旧 review ZIP 18453504572 SHA-256 `8321c8f56b9500a32d41321127d467c7c3beebcbf61960dec1ca32f7f9b69e44`；upstream ZIP 18454042671 SHA-256 `77294ecc15012f7a4df73df5d5636278f7aaf19ae9bded53ee28912ec8168597`；分别 2/83 成员 CRC 全通过，历史 releaseGatePassed=false 不抹除。
- 全部 98 分类、86 组合、1809 旧 ID 逐项枚举；304 个真实服务候选经现有域/ID 比对及官方 HTTPS 页面取证。选择 232 个新独立 ID、436 新 DOMAIN 精确选择器、0 删除、0 新后缀、0 IP；116 个拥有额外已取证精确主机。页面取证记录 SHA-256、状态、最终地址、可见身份和链接，不将链接当作目标端点实机或 API 调用。
- 1809→2041 ID，16520→18608 路径（+2088/-0，原路径 364 字节改变；其中组合及元数据，新独立服务不改旧单项字节）；相对 main 1781→2041 ID、16268→18608 路径（+2340/-0）。300 历史退役、原订阅、已审重叠、旧服务优先级不变。
- 上游锁、代码、工作流、门禁及默认广告包不变。原 24 个区域增量不撤回；本轮不对区域兜底新增未经 ownerRoot 核实的精确域。规则可独立订阅，不表示区域或所有 APP 请求已经覆盖。
- 区域静态命中（对 436 新精确域）：国内 52、海外 45、两边均不命中 339；各域的区域匹配及业务地域线索见 evidence TSV。既有 curated absent 口径不等于这个新样本。全为精确新 owner，无既有 owner 专属后缀锚点，保持现门禁，绝不补父域来制造通过。
- 国内优先选官方政务、银行、大学、医疗和本地公用事业精确入口；国际银行保留为金融机构门户而不冒充国内/美国银行。影像设备厂家及 DICOM 软件官网只作独立精确项并加入 medicine；不把尚未核实设备通信的项目放入既有无 review 标识的 medical-imaging 组合。办公、AI、开发、存储优先证实的同主体控制台/文档/下载/登录；不收共享租户、CDN 父域、私有遥测、未知 API、广告或未选 17k 上游。
- 每个新独立 ID 配独立正例、子域及伪后缀负例、并行参考路由；既有正负例不改。网站入口与文档证据项保留 review 标记；动态 App、设备、真实账号、支付、同步事务尚未验证。Loon 独立真机 0/9 暂停。

### 逐类别的新增与未收录

库存计数包括目录内同主分类所有 ID（不是用户覆盖率）；对无新增分类仍逐项枚举原库存、组合成员和现有前缀，不能证明未知业务不存在。无确证新项时保持原样，拒绝仅因数量增加或上游差异导入。具体 ID/源、拒绝及精确主机见两个 TSV。

| 类别 | 原库存 | 本轮库存 | 确证补项（新独立 ID） | 未收录/待核 ID |
|---|---:|---:|---|---|
| 学术（academic） | 1 | 1 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 增强广告专项（ad-extended） | 12 | 12 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 广告专用主机增强精选（ads-reviewed-plus） | 2 | 2 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 厂商广告精确端点精选（ads-vendor-reviewed） | 13 | 13 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 航天科技（aerospace） | 1 | 1 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 人工智能（ai） | 1 | 1 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| AI 工具及平台（ai-tools） | 64 | 72 | coze-global, deepinfra, dify, lmstudio, modelscope, siliconflow, stability-ai, stepfun | coze-cn |
| 航空公司（airlines） | 18 | 18 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 数据分析平台（analytics） | 1 | 1 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 苹果大陆端点精选（apple-cn-selected） | 3 | 3 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 苹果生态（apple-family） | 16 | 16 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 苹果组合（apple-suite） | 1 | 1 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 音乐播客（audio） | 19 | 23 | audible, iheart, pandora, siriusxm | 本轮无待核样本；不代表无缺口 |
| 汽车服务（automotive） | 21 | 33 | audi, changan, chargepoint, kia, lexus, lucid-motors, mercedes-benz, polestar, rivian, shell, toyota, volkswagen | evgo, ford, gac, honda, hyundai, starcharge, zeekr |
| 国内银行（banks-cn） | 25 | 31 | ahrcu, bank-qingdao, bank-tianjin, mybank, qilu-bank, webank | bank-guiyang, bank-hebei, bank-jiangsu, bank-jinan, bank-suzhou, bank-zhengzhou |
| 美国银行与信用卡（banks-us） | 10 | 11 | citizens-bank | capitalone, discover-bank, pnc-bank |
| 基础拦截（basic） | 4 | 4 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 大型独立过滤包（bulk-filter） | 1 | 1 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 字节跳动国内业务精选（bytedance-services） | 9 | 9 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 国内CDN厂商精选（cdn-cn-selected） | 1 | 1 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 境外CDN厂商精选（cdn-global-selected） | 1 | 1 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 内容分发（cdn-platform） | 17 | 19 | bunny-net, keycdn | cdnetworks |
| 云存储（cloud） | 1 | 1 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 云服务（cloud-host） | 34 | 37 | exoscale, ovhcloud, upcloud | scaleway |
| 中文社区（cn-social） | 32 | 32 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 国内影音（cn-video） | 1 | 1 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 创意设计（creative） | 30 | 31 | biorender | 本轮无待核样本；不代表无缺口 |
| 数字资产服务精选（crypto-services） | 16 | 16 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 开发工具（devtools） | 74 | 99 | apache-foundation, bun, caddy, clickhouse, confluent, datadog, deno, elastic, gradle, jsr, mariadb, newrelic, nextjs, nuxt, pnpm, postgresql, postman, react, sonarsource, sqlite, svelte, vite, vuejs, yarn, zed | mysql |
| DNS 安全专项（dns-security-special） | 1 | 1 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 大陆游戏与厂商下载精选（download-cn-selected） | 4 | 4 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 厂商软件下载端点精选（download-vendor-selected） | 3 | 3 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 教育科研（education） | 49 | 49 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 邮箱（email） | 1 | 1 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 增强拦截（enhanced） | 3 | 3 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| PCDN 拦截专项（filter-special） | 2 | 2 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 运动健身（fitness-wellness） | 17 | 20 | eightsleep, oura, sleepcycle | whoop |
| 游戏（game） | 1 | 1 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 国内游戏与共享交付端点精选（game-download-cn-expanded） | 2 | 2 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 国内游戏（gaming-cn） | 22 | 22 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 游戏平台（gaming-games） | 57 | 60 | eurogamer, gamespot, godot | ign, unreal-engine |
| 海外精选（global） | 1 | 1 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 海外业务上游分类精选（global-reviewed-expanded） | 1 | 1 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 谷歌生态（google-family） | 20 | 20 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 谷歌组合（google-suite） | 1 | 1 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 中国政务服务（government-services） | 1 | 2 | party12371 | chinacourt |
| 设备厂商（hardware） | 43 | 49 | bose, nothing, realme, seagate, sennheiser, tplink | jbl, sandisk |
| 共享身份认证（identity-shared） | 1 | 1 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 智能家居（iot） | 24 | 31 | ezviz, imou, kasa, nanoleaf, philips-hue, sonos, tapo | 本轮无待核样本；不代表无缺口 |
| 局域网专项（lan-local） | 1 | 1 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 物流快递（logistics） | 20 | 24 | cosco-shipping, huolala, lalamove, yunmanman | 本轮无待核样本；不代表无缺口 |
| 电子邮件（mail-more） | 12 | 15 | fastmail, mailfence, thunderbird | fastmail-help |
| 国内精选（mainland） | 1 | 1 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 大陆业务上游分类精选（mainland-reviewed-expanded） | 1 | 1 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 经济数据与金融机构官网（markets-portals） | 36 | 48 | chinaclear, chinamoney, cninfo, dbs, hangseng, mizuhobank, mufg, ocbc, shfe, sse, szse, uob | bse-cn, cffex, chinabond, czce, dce |
| 医学机构与数据库官网（med-portals） | 35 | 37 | cms-us, nhsbt | 本轮无待核样本；不代表无缺口 |
| 国内媒体（media-cn） | 1 | 1 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 国内影音服务精选（media-cn-expanded） | 25 | 25 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 海外媒体（media-global） | 2 | 2 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 医学影像与放射学（medical-imaging） | 18 | 23 | canon-medical, ge-healthcare, osirix, radiant-viewer, siemens-healthineers | microdicom |
| 医学健康与临床（medicine） | 27 | 43 | alihealth, china-cdc, dexcom, drugs-com, goodrx, healthcare-gov, medicare, teladoc-health, walgreens, zocdoc, amboss, kenhub, lecturio, medicalnewstoday, osmosis, statnews | china-medical-journal, cma-med, cvs-health, jd-health, medtronic, pingan-health |
| 通讯社交（messaging） | 33 | 37 | joinmastodon, meetup, mewe, nextdoor | 本轮无待核样本；不代表无缺口 |
| 微软组合（microsoft-suite） | 1 | 1 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 微软生态（ms-family） | 11 | 11 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 原生网络安全专项（native-security-filter） | 1 | 1 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 网络服务（network） | 23 | 26 | controld, nextdns, quad9 | 本轮无待核样本；不代表无缺口 |
| 网络地址专项（network-ip-special） | 4 | 4 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 虚拟组网（network-overlay） | 4 | 4 | 无确证新增；保留现有 | openvpn, wireguard |
| 海外新闻与宏观财经（news） | 38 | 38 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 中文资讯（news-cn） | 11 | 20 | caixin, chinadaily, eeo, gmw, huanqiu, people-cn, stcn, xinhuanet, yicai | hexun, thepaper |
| 国际资讯（news-intl） | 48 | 51 | abc-au, propublica, sbs-au | cbc-ca, smh |
| 办公协作（office-tools） | 66 | 70 | mattermost, onlyoffice, rocket-chat, zulip | overleaf |
| 支付（payment） | 1 | 1 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 金融支付（payments） | 49 | 55 | adyen, jcb, octopus-hk, paypay-jp, plaid, tonghuashun | bochk, payoneer, smbc |
| 隐私追踪（privacy） | 4 | 4 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 国际组织与公共科研文化官网（public-portals） | 26 | 26 | 无确证新增；保留现有 | chinalaw |
| 阅读出版（reading） | 24 | 28 | bookwalker, kobo, libby, overdrive | 本轮无待核样本；不代表无缺口 |
| 资料查询（reference） | 16 | 17 | rottentomatoes | 本轮无待核样本；不代表无缺口 |
| 地区规则与兜底（regional-fallback） | 3 | 3 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 科研文献（research） | 36 | 41 | frontiers, mdpi, newscientist, researchsquare, scientificamerican | pubchem, acm, acs, annualreviews, aps, plos, rsc |
| 搜索服务（search） | 12 | 12 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 安全与证书（security-tools） | 40 | 52 | dashlane, fortinet, keeper, malwarebytes, okta, paloalto, semgrep, shodan, snyk, urlscan, virustotal, yubico | sophos |
| 电商购物（shopping） | 51 | 57 | aldi-us, kroger, lidl, gumroad, indiegogo, kickstarter | freshhippo |
| 海外购物与海淘（shopping-overseas） | 53 | 53 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 社交（social） | 9 | 9 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 存储与传输（storage） | 20 | 31 | backblaze, box-cloud, filen, idrive, pcloud, rclone, resilio, sync-com, syncthing, wetransfer, wormhole | 本轮无待核样本；不代表无缺口 |
| 美国流媒体服务精选（stream-us-selected） | 21 | 21 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 海外影音（streaming） | 37 | 43 | britbox, crunchyroll, curiositystream, paramountplus, peacock, shudder | 本轮无待核样本；不代表无缺口 |
| 操作系统（systems） | 30 | 30 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 通信运营商（telecom） | 40 | 46 | airalo, fido-ca, holafly, koodo, lebara, nomad-esim | 本轮无待核样本；不代表无缺口 |
| 追踪统计增强精选（tracking-reviewed-plus） | 2 | 2 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 厂商统计与诊断精选（tracking-vendor-reviewed） | 2 | 2 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 出行生活（travel） | 44 | 59 | avis, bjsubway, citymapper, deliveroo, enterprise-rentacar, flixbus, gojek, grab, hertz, jr-east, justeat, klook, nationalrail, omio, wolt | agoda, deutsche-bahn, foodpanda, kkday, mtr-hk, shmetro, sncf-connect, tfl |
| 高校官网（uni-portals） | 80 | 92 | ahmu, ahnu, bucm, fudan, hfut, nju, pku, sjtu, tsinghua, ustc, whu, zju | hust, scu, sysu |
| 上游原生兼容订阅（upstream-compatible） | 82 | 82 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 国内公用事业（utilities-cn） | 3 | 4 | crcgas | beijing-gas, china-gas |
| 商业VPN服务（vpn-services） | 8 | 8 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |
| 招聘与企业（work-cn） | 14 | 14 | 无确证新增；保留现有 | 本轮无待核样本；不代表无缺口 |

### 全部 86 组合的成员核对

原成员顺序均保留；只在语义匹配的组合尾追加明确成员。

| 组合 | 原成员 | 新成员 | 新增成员 |
|---|---:|---:|---|
| payment | 3 | 3 | — |
| ai | 4 | 4 | — |
| academic | 4 | 4 | — |
| email | 3 | 3 | — |
| cloud | 3 | 3 | — |
| media-cn | 3 | 3 | — |
| media-global | 7 | 7 | — |
| game | 4 | 4 | — |
| social | 16 | 16 | — |
| mainland | 6 | 6 | — |
| global | 3 | 3 | — |
| apple-suite | 4 | 4 | — |
| google-suite | 6 | 6 | — |
| microsoft-suite | 3 | 3 | — |
| basic | 3 | 3 | — |
| enhanced | 5 | 5 | — |
| apple-family | 21 | 21 | — |
| google-family | 27 | 27 | — |
| ms-family | 20 | 20 | — |
| ai-tools | 65 | 73 | coze-global, deepinfra, dify, lmstudio, modelscope, siliconflow, stability-ai, stepfun |
| devtools | 81 | 106 | apache-foundation, bun, caddy, clickhouse, confluent, datadog, deno, elastic, gradle, jsr, mariadb, newrelic, nextjs, nuxt, pnpm, postgresql, postman, react, sonarsource, sqlite, svelte, vite, vuejs, yarn, zed |
| cloud-host | 35 | 38 | exoscale, ovhcloud, upcloud |
| cdn-platform | 16 | 18 | bunny-net, keycdn |
| mail-more | 11 | 14 | fastmail, mailfence, thunderbird |
| storage | 19 | 30 | backblaze, box-cloud, filen, idrive, pcloud, rclone, resilio, sync-com, syncthing, wetransfer, wormhole |
| systems | 30 | 30 | — |
| office-tools | 69 | 73 | mattermost, onlyoffice, rocket-chat, zulip |
| creative | 42 | 43 | biorender |
| payments | 82 | 88 | adyen, jcb, octopus-hk, paypay-jp, plaid, tonghuashun |
| education | 58 | 58 | — |
| reference | 15 | 16 | rottentomatoes |
| cn-video | 22 | 22 | — |
| audio | 19 | 23 | audible, iheart, pandora, siriusxm |
| streaming | 55 | 61 | britbox, crunchyroll, curiositystream, paramountplus, peacock, shudder |
| messaging | 32 | 36 | joinmastodon, meetup, mewe, nextdoor |
| cn-social | 32 | 32 | — |
| shopping | 50 | 56 | aldi-us, kroger, lidl, gumroad, indiegogo, kickstarter |
| travel | 60 | 75 | avis, bjsubway, citymapper, deliveroo, enterprise-rentacar, flixbus, gojek, grab, hertz, jr-east, justeat, klook, nationalrail, omio, wolt |
| logistics | 19 | 23 | cosco-shipping, huolala, lalamove, yunmanman |
| gaming-games | 56 | 59 | eurogamer, gamespot, godot |
| gaming-cn | 22 | 22 | — |
| news-intl | 48 | 51 | abc-au, propublica, sbs-au |
| news-cn | 12 | 21 | caixin, chinadaily, eeo, gmw, huanqiu, people-cn, stcn, xinhuanet, yicai |
| reading | 24 | 28 | bookwalker, kobo, libby, overdrive |
| hardware | 42 | 48 | bose, nothing, realme, seagate, sennheiser, tplink |
| iot | 23 | 30 | ezviz, imou, kasa, nanoleaf, philips-hue, sonos, tapo |
| network | 30 | 33 | controld, nextdns, quad9 |
| telecom | 39 | 45 | airalo, fido-ca, holafly, koodo, lebara, nomad-esim |
| security-tools | 40 | 52 | dashlane, fortinet, keeper, malwarebytes, okta, paloalto, semgrep, shodan, snyk, urlscan, virustotal, yubico |
| automotive | 20 | 32 | audi, changan, chargepoint, kia, lexus, lucid-motors, mercedes-benz, polestar, rivian, shell, toyota, volkswagen |
| work-cn | 13 | 13 | — |
| search | 15 | 15 | — |
| medicine | 42 | 63 | alihealth, china-cdc, dexcom, drugs-com, goodrx, healthcare-gov, medicare, teladoc-health, walgreens, zocdoc, amboss, canon-medical, ge-healthcare, kenhub, lecturio, medicalnewstoday, osirix, osmosis, radiant-viewer, siemens-healthineers, statnews |
| research | 40 | 45 | frontiers, mdpi, newscientist, researchsquare, scientificamerican |
| ad-extended | 15 | 15 | — |
| privacy | 4 | 4 | — |
| banks-cn | 24 | 30 | ahrcu, bank-qingdao, bank-tianjin, mybank, qilu-bank, webank |
| banks-us | 9 | 10 | citizens-bank |
| airlines | 17 | 17 | — |
| medical-imaging | 17 | 17 | — |
| vpn-services | 7 | 7 | — |
| network-overlay | 3 | 3 | — |
| fitness-wellness | 16 | 19 | eightsleep, oura, sleepcycle |
| crypto-services | 15 | 15 | — |
| bytedance-services | 10 | 10 | — |
| media-cn-expanded | 24 | 24 | — |
| stream-us-selected | 20 | 20 | — |
| download-cn-selected | 4 | 4 | — |
| apple-cn-selected | 2 | 2 | — |
| ads-reviewed-plus | 16 | 16 | — |
| tracking-reviewed-plus | 5 | 5 | — |
| cdn-cn-selected | 6 | 6 | — |
| cdn-global-selected | 7 | 7 | — |
| mainland-reviewed-expanded | 151 | 151 | — |
| global-reviewed-expanded | 506 | 506 | — |
| ads-vendor-reviewed | 28 | 28 | — |
| tracking-vendor-reviewed | 6 | 6 | — |
| game-download-cn-expanded | 3 | 3 | — |
| download-vendor-selected | 8 | 8 | — |
| med-portals | 34 | 36 | cms-us, nhsbt |
| uni-portals | 79 | 91 | ahmu, ahnu, bucm, fudan, hfut, nju, pku, sjtu, tsinghua, ustc, whu, zju |
| markets-portals | 35 | 47 | chinaclear, chinamoney, cninfo, dbs, hangseng, mizuhobank, mufg, ocbc, shfe, sse, szse, uob |
| public-portals | 25 | 25 | — |
| news | 74 | 77 | abc-au, propublica, sbs-au |
| shopping-overseas | 64 | 67 | aldi-us, kroger, lidl |
| utilities-cn | 2 | 3 | crcgas |

### 复验文件与限制

- [逐项库存](coverage-audit-20270102-inventory.tsv)：全 ID 清单，已有主分类、组合、核心选择器类型、证据数量与核验边界。
- [原始取证索引](coverage-audit-20270102-evidence.tsv)：每个试探站点、响应身份、内容 SHA、接受/拒绝、实际官方功能链接、文档取证和区域静态命中。非 2xx 或识别不足不等于业务停服。
- CI 必须在本次新 HEAD 实际完成，真实 source preview 必须检查各族门禁。工程验证、来源发布审批分别记录。禁止发版、改 Stable 或 main、改历史结果，未经过 CGC 批准禁止合并。

### DOT 独立范围纠正

对第二轮候选核对 news 的既定海外新闻与宏观财经范围：9 个新国内媒体仅保留在 news-cn 和独立订阅，不纳入 news。原 74 成员顺序不变，新增海外 3 项后为 77 成员。原有核心服务、所有独立路径、区域规则、来源锁及其他组合保持。
