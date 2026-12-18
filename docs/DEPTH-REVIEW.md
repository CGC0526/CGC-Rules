# 2.1 候选深度复核

基准正式版本 2.0.0，以下是候选修改和审查记录；不代表完整业务流量已通过设备验证。

日期：2026-12-19（北京时间）。

| ID | 结论 | 新增或保留依据 |
|---|---|---|
| lastfm | 可补，新增 Last.fm 网站及精确 API 主机；保留旧 Fastly 主机 | [Last.fm API](https://www.last.fm/tr/api/intro) 明确 API 根地址；网站与 API 同时存在于已锁定 v2fly 数据。图片 CDN 未经同等证据确认暂保留待核；不扩大 Fastly 范围。 |
| google-meet | 可补，新增精确 meetings.googleapis.com、stream.meet.google.com、meet.turns.goog、workspace.turns.goog；保留 meet.google.com | [Google 官方企业会议网络说明](https://knowledge.workspace.google.com/admin/meet/prepare-your-network-for-meet-meetings-and-live-streams) 分别指明 API、直播及媒体 SNI。仅添加专用名称，和 Google/共享 Google 后缀的重叠以现有小集合优先为准。账号、通用静态域、聊天与文档域不转移；UDP/媒体 IP 规则不在本次域名候选中。 |
| testflight | 保留现用精确主机，待补专用下载证据 | [Apple TestFlight](https://developer.apple.com/testflight/) 和 [Apple 企业网络说明](https://support.apple.com/en-us/101555)；系统 Beta Updates/Feedback Assistant 与 TestFlight 并非同义，不转移 App Store/系统更新共享主机。 |
| youtube-music | 保留现用精确主机；通用 YouTube API 不另占 | [YouTube Data API](https://developers.google.com/youtube/data) 属通用 YouTube 业务，不能仅因音乐为内容子类进行归属迁移。 |
| hamivideo | 可补，增加三个已核实的精确静态/图片资源主机 | [中华电信服务说明](https://www.cht.com.tw/home/campaign/hamivideo/vod) 和 [Hami Video 官方 FAQ](https://hamivideo.hinet.net/qa.do) 确认业务入口；在该 FAQ 的现时 HTML 直接核对到 apl-hamivideo.cdn.hinet.net（导航图标）、static-hamivideo.cdn.hinet.net（CSS）、static-hamivideo2.cdn.hinet.net（登录教学视频），只新增这些专用精确主机。其余播放服务缺证，保留待核；不转移 hinet 的通用 SSP/广告主机。 |

| kubernetes | 可补，新增项目基础设施域 k8s.io | [官方下载说明](https://kubernetes.io/releases/download/) 验证 registry、dl、sbom 等分支主机；上游原始项目域同样列明。 |
| haveibeenpwned | 可补，精确 API | [官方 API](https://haveibeenpwned.com/API/v3) 指明 api.pwnedpasswords.com；不扩大为其他主机。 |
| nexusmods | 可补，精确文件下载主机 | [官方帮助](https://help.nexusmods.com/article/92-im-having-download-issues-what-can-i-do) 确认 files.nexus-cdn.com；不泛化第三方 CDN。 |

待继续完成原有 258 个单规则单项的逐项分诊，注意单一后缀本身可覆盖整个独立品牌树；不因数量少机械扩张。

## 第二轮补强（第一方页面交叉证据）

下列品牌域均在固定上游原文中，并经独立第一方页面或同一品牌直接跳转对照；未读到品牌内容、共享平台或不同独立应用的候选不纳入。对每个新匹配补充正、反例测试。

| ID | 域名 | 对照页面 | 核对结果 |
|---|---|---|---|
| dart | dartpad.dev | https://dartpad.dev/ | DartPad (https://dartpad.dev/) |
| redis | redislabs.com | https://redislabs.com/ | Redis - Real-time data for agents & apps (https://redislabs.com/ ; rewritten summary of https://redis.io/) |
| hashicorp | nomadproject.io | https://nomadproject.io/ | Nomad  /  HashiCorp Developer (https://nomadproject.io/ ; rewritten summary of https://developer.hashicorp.com/nomad) |
| hashicorp | terraform.io | https://terraform.io/ | Terraform  /  HashiCorp Developer (https://terraform.io/ ; rewritten summary of https://developer.hashicorp.com/terraform) |
| hashicorp | vaultproject.io | https://vaultproject.io/ | Vault  /  HashiCorp Developer (https://vaultproject.io/ ; rewritten summary of https://developer.hashicorp.com/vault) |
| hashicorp | vagrantup.com | https://vagrantup.com/ | Vagrant  /  HashiCorp Developer (https://vagrantup.com/ ; rewritten summary of https://developer.hashicorp.com/vagrant) |
| bootstrap | getbootstrap.com | https://getbootstrap.com/ | Bootstrap · The most popular HTML, CSS, and JS library in the world. (https://getbootstrap.com/) |
| digitalocean | do.co | https://do.co/ | AI-Native Cloud  /  DigitalOcean (https://do.co/ ; rewritten summary of https://www.digitalocean.com/) |
| unity | unity3d.com | https://unity3d.com/ | Unity: Develop, Deploy, and Grow  /  The World's Leading Game Engine (https://unity3d.com/ ; rewritten summary of https://unity.com/) |
| unitychina | unity.cn | https://unity.cn/ | Unity官网 - 实时内容开发平台  /  3D、2D、VR & AR可视化 (https://unity.cn/) |
| wise | transferwise.com | https://transferwise.com/ | Wise: The international account  /  Money without borders  /  Wise United Kingdom (https://transferwise.com/ ; rewritten summary of https://wise.com/) |
| squareup | sellercommunity.com | https://sellercommunity.com/ | Square Community  /  Square Community - Share, learn and connect (https://sellercommunity.com/ ; rewritten summary of https://community.squareup.com/) |
| standardchartered | sc.com | https://sc.com/ | Standard Chartered Bank (https://sc.com/ ; rewritten summary of https://www.sc.com/) |
| eastmoney | dfcfw.com | https://dfcfw.com/ | 东方财富网：财经门户，提供专业的财经、股票、行情、证券、基金、理财、银行、保险、信托、期货、黄金、股吧、博客等各类财经资讯及数据 (https://dfcfw.com/ ; rewritten summary of https://www.eastmoney.com/) |
| wanfang | wf.pub | https://wf.pub/ | 万方学术云 (https://wf.pub/) |
| taylorfrancis | taylorandfrancis.com | https://taylorandfrancis.com/ | Taylor & Francis – Fostering human progress through knowledge (https://taylorandfrancis.com/) |
| qingtingfm | qingting.fm | https://qingting.fm/ | 有声小说-有声读物-电台广播在线听书-蜻蜓FM (https://qingting.fm/ ; rewritten summary of https://www.qtfm.cn/) |
| okjike | jike.city | https://jike.city/ | 即刻 (https://jike.city/ ; rewritten summary of https://web.okjike.com/) |
| okjike | ruguoapp.com | https://ruguoapp.com/ | 即刻App (https://ruguoapp.com/) |
| bangumi | bgm.tv | https://bgm.tv/ | Bangumi 番组计划 (https://bgm.tv/) |
| bangumi | chii.in | https://chii.in/ | Bangumi 番组计划 (https://chii.in/) |
| organicmaps | omaps.app | https://omaps.app/ | Download and Install Organic Maps (https://omaps.app/) |
| rockstar | rockstarnorth.com | https://rockstarnorth.com/ | Rockstar North (https://rockstarnorth.com/) |
| bethesda | bethesdagamestudios.com | https://bethesdagamestudios.com/ | Bethesda Game Studios (https://bethesdagamestudios.com/) |
| bethesda | bethsoft.com | https://bethsoft.com/ | Home  /  Bethesda.net (https://bethsoft.com/ ; rewritten summary of https://bethesda.net/en-US) |
| ap | apnews.com | https://apnews.com/ | Associated Press News: Breaking News, Latest Headlines and Videos  /  AP News (https://apnews.com/) |
| lg | lge.com | https://lge.com/ | LG Electronics & Home Appliances  /  Shop Now  /  LG USA (https://lge.com/ ; rewritten summary of https://www.lg.com/us/) |
| mikrotik | routerboard.com | https://routerboard.com/ | MikroTik · Products (https://routerboard.com/ ; rewritten summary of https://mikrotik.com/products) |

## 专用功能端点进一步补强

| ID | 新增 | 第一方来源 | 限定 |
|---|---|---|---|
| khanacademy | kastatic.org kasandbox.org | https://support.khanacademy.org/hc/en-us/articles/203580580-Which-sites-domains-do-I-need-to-allow-so-my-students-can-access-all-of-Khan-Academy | 两个专用静态/沙箱域；共享 YouTube、AWS、登录等不转移 |
| curseforge | forgecdn.net | https://support.curseforge.com/support/solutions/articles/9000284625-supported-html-tags-css-for-project-descriptions | 官方项目资源 CDN 域 |
| zoom | zoomstatus.com zoomapp.cloud zoomonprem.com | https://support.zoom.com/hc/ja/article?id=zm_kb&sysparm_article=KB0060548 | 官方支持状态、Zoom 自建应用；企业连接器域有独立官方资料 |
| tuya | =openapi.tuyacn.com =openapi.tuyaus.com =openapi-ueaz.tuyaus.com =openapi.tuyaeu.com =openapi-weaz.tuyaeu.com =openapi.tuyain.com =openapi-sg.iotbing.com | https://developer.tuya.com/en/docs/iot/api-request?id=Ka4a8uuo1j4t4 | 官方七区域云 API 精确主机，避免泛匹配非明确业务域 |
| homeassistant | =account.nabucasa.com | https://support.nabucasa.com/hc/en-us/articles/40947455995421-What-changes-when-Home-Assistant-Cloud-becomes-Home-Assistant-Link | Home Assistant Link 官方账号入口；不纳入用户实例或自定义远程地址 |
| google-news | 保留现用精确主机 | https://support.google.com/googlenews/answer/7689843?hl=en | 已核实当前新闻专用入口，账户和通用静态域不转移 |

Netflix 官方网络说明 https://help.netflix.com/en/node/14424 列出的三枚 netflix.com 主机已被现有后缀命中；fast.com 属测速业务，暂不混入视频集合。Supabase 官方 https://supabase.com/kb/troubleshooting/nxdomain-error-connecting-to-a-supabase-project 确认 supabase.co 项目域为多租户；不将该后缀等同单一应用，现用 supabase.com 仅覆盖平台主站及控制台等范围。ZeroTier 官方 https://docs.zerotier.com/enterprise-deployment/ 验证 my.zerotier.com 与 central.zerotier.com 已被现用后缀纳入。

## 资源与分享入口

| ID | 新增 | 第一方来源 | 限定 |
|---|---|---|---|
| zendesk | =static.zdassets.com | https://support.zendesk.com/hc/en-us/articles/4408842860186-Configuring-your-firewall-for-use-with-Zendesk | 官方明确核心静态资源的精确主机；不扩大租户内容域 |
| pocketcasts | pca.st | https://support.pocketcasts.com/knowledge-base/sharing-podcasts-and-episodes/ | 官方分享及嵌入播放器链接专用域 |
| dailymotion | dmcdn.net | https://developers.dailymotion.com/docs/embed-with-oembed | 官方嵌入缩略图实例，另在官方 video fields 文档验证两个不同子域；上游明确服务 CDN |

## 运营商与银行常用业务入口

下列匹配在锁定原始来源存在，并在运营商或银行官方页面明确确认营业厅/官方门户归属。保留其既有同品牌域，不将其他机构或共享服务混入。

| ID | 新增 | 官方证据 |
|---|---|---|
| boc | bankofchina.com | https://www.bankofchina.com/custserv/cs1/200812/t20081212_257687.html |
| chinamobile | 10086.cn | https://www.chinamobile.com/support/service/channel/mobile/ |
| chinatelecom | 189.cn | https://www.chinatelecom.com.cn/about/03/index.html |
| chinaunicom | 10010.com | https://www.10010.com/wt_links/ |
| chinabroadnet | 10099.com.cn | https://m.10099.com.cn/h5wap/busiClient/account/d100/ |

## 正式 v2.0.0 的 258 项浅规则逐项分诊

依据正式 provenance、当前候选与每项原始锁定文件；保留已发布匹配，并检查其他所有单项是否已经覆盖备选域。这里的“保留”表示当前证据范围合理/没有批准的新匹配，不等同完整 App 流量已验证。只对确证改善的域执行修改；其余按记录进入长期复核。

- 域外候选待补证：137
- 人工依据保留：25
- 专项范围保留：17
- 源内根域保留：40
- 已补强：36
- 精确边界保留：3

| ID | 基准类型 | 基准域 | 来源 | 分诊结论 | 候选新增 | 理由或待验 |
|---|---|---|---|---|---|---|
| 115 | DOMAIN-SUFFIX | 115.com | 115 | 域外候选待补证 | — | 锁定源剩 13 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 115cdn.com, 115cdn.net, 115cloud.cn |
| 2kgames | DOMAIN-SUFFIX | 2kgames.com | 2kgames | 域外候选待补证 | — | 锁定源剩 5 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 2k.com, 2kcoretech.online, 2kct.onl |
| 58tongcheng | DOMAIN-SUFFIX | 58.com | 58tongcheng | 域外候选待补证 | — | 锁定源剩 42 个未匹配非广告域、1 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 58.com.cn, 5858.com, 58antenna.cn |
| abc | DOMAIN-SUFFIX | abc.com | abc | 域外候选待补证 | — | 锁定源剩 3 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 abc-studios.com, abcnews.com, edgedatg.com |
| accuweather | DOMAIN-SUFFIX | accuweather.com | accuweather | 域外候选待补证 | — | 锁定源剩 1 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 awxcdn.com |
| acr | DOMAIN-SUFFIX | acr.org | @acr | 人工依据保留 | — | 原人工证据单后缀涵盖现有根域及子域；未发现已核实的新专用域 |
| activision | DOMAIN-SUFFIX | activision.com | activision | 域外候选待补证 | — | 锁定源剩 20 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 callofduty.com, callofdutyendowment.com, callofdutyendowment.org |
| ads | DOMAIN | pagead.l.google.com | google | 专项范围保留 | — | 精确广告、追踪或调度主机为预定范围；不扩大拦截 |
| ads-cctv | DOMAIN | ad.cctv.com | cctv | 专项范围保留 | — | 精确广告、追踪或调度主机为预定范围；不扩大拦截 |
| ads-google | DOMAIN | adservice.google.com | google | 专项范围保留 | — | 精确广告、追踪或调度主机为预定范围；不扩大拦截 |
| ads-kugou | DOMAIN | ads.service.kugou.com | kugou | 专项范围保留 | — | 精确广告、追踪或调度主机为预定范围；不扩大拦截 |
| ads-netease | DOMAIN | ads.music.126.net | netease | 专项范围保留 | — | 精确广告、追踪或调度主机为预定范围；不扩大拦截 |
| ads-sohu | DOMAIN | ads.sohu.com | sohu | 专项范围保留 | — | 精确广告、追踪或调度主机为预定范围；不扩大拦截 |
| ads-tme | DOMAIN | ad.tencentmusic.com | tencent-tme | 专项范围保留 | — | 精确广告、追踪或调度主机为预定范围；不扩大拦截 |
| ads-yahoo | DOMAIN | ads.yahoo.com | yahoo | 专项范围保留 | — | 精确广告、追踪或调度主机为预定范围；不扩大拦截 |
| afp | DOMAIN-SUFFIX | afp.com | afp | 域外候选待补证 | — | 锁定源剩 1 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 afpforum.com |
| ajr | DOMAIN-SUFFIX | ajronline.org | @ajr | 人工依据保留 | — | 原人工证据单后缀涵盖现有根域及子域；未发现已核实的新专用域 |
| alibaba | DOMAIN-SUFFIX | alibaba.com | alibaba | 域外候选待补证 | — | 锁定源剩 182 个未匹配非广告域、13 个引用；9 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 56che.com, 88cha.com, 95095.com |
| aligames | DOMAIN-SUFFIX | aligames.com | aligames | 域外候选待补证 | — | 锁定源剩 4 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 9game.cn, jiaoyimao.cn, jiaoyimao.com |
| amazontrust | DOMAIN-SUFFIX | amazontrust.com | amazontrust | 专项范围保留 | — | 证书验证用途，不能因 AWS 归属扩大到通用云服务 |
| amc | DOMAIN-SUFFIX | amc.com | amc | 域外候选待补证 | — | 锁定源剩 4 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 amcn.com, amcnetworks.com, amcplus.com |
| anandtech | DOMAIN-SUFFIX | anandtech.com | anandtech | 源内根域保留 | — | 未见源内新的未匹配专用域；另 0 个已由其他单项覆盖。保留现有边界不抢占 |
| ap | DOMAIN-SUFFIX | ap.org | ap | 已补强 | apnews.com | 已新增第一方文档或页面交叉证实的独立域/专用主机；详见前文 |
| apns | DOMAIN-SUFFIX | push.apple.com | @apple | 专项范围保留 | — | 仅苹果推送专用后缀；Apple 其他用途不纳入 |
| apple-cdn | DOMAIN-SUFFIX | mzstatic.com | apple | 专项范围保留 | — | 仅 Apple 图片/静态服务；不把 Apple 主域、登录和业务子集混入 |
| arxiv | DOMAIN-SUFFIX | arxiv.org | @arxiv | 人工依据保留 | — | 原人工证据单后缀涵盖现有根域及子域；未发现已核实的新专用域 |
| asahi | DOMAIN-SUFFIX | asahi.com | asahi | 域外候选待补证 | — | 锁定源剩 6 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 aiasahi.jp, asagaku.com, asahicom.jp |
| bamtech | DOMAIN-SUFFIX | bamtech.net | bamtech | 域外候选待补证 | — | 锁定源剩 2 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 bamgrid.com, dmed.technology |
| bandcamp | DOMAIN-SUFFIX | bandcamp.com | bandcamp | 域外候选待补证 | — | 锁定源剩 1 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 bcbits.com |
| bangumi | DOMAIN-SUFFIX | bangumi.tv | bangumi | 已补强 | bgm.tv, chii.in | 已新增第一方文档或页面交叉证实的独立域/专用主机；详见前文 |
| barrons | DOMAIN-SUFFIX | barrons.com | barrons | 域外候选待补证 | — | 锁定源剩 3 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 barrons-advisor.com, barrons-conferences.com, wsjbarrons.com |
| bethesda | DOMAIN-SUFFIX | bethesda.net | bethesda | 已补强 | bethesdagamestudios.com, bethsoft.com | 已新增第一方文档或页面交叉证实的独立域/专用主机；详见前文 |
| blender | DOMAIN-SUFFIX | blender.org | blender | 域外候选待补证 | — | 锁定源剩 2 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 bigbuckbunny.org, elephantsdream.org |
| bmj | DOMAIN-SUFFIX | bmj.com | @bmj | 人工依据保留 | — | 原人工证据单后缀涵盖现有根域及子域；未发现已核实的新专用域 |
| boc | DOMAIN-SUFFIX | boc.cn | boc | 已补强 | bankofchina.com | 已新增第一方文档或页面交叉证实的独立域/专用主机；详见前文 |
| bootstrap | DOMAIN-SUFFIX | bootstrapcdn.com | bootstrap | 已补强 | getbootstrap.com | 已新增第一方文档或页面交叉证实的独立域/专用主机；详见前文 |
| brilliant | DOMAIN-SUFFIX | brilliant.org | brilliant | 源内根域保留 | — | 未见源内新的未匹配专用域；另 0 个已由其他单项覆盖。保留现有边界不抢占 |
| broadcom | DOMAIN-SUFFIX | broadcom.com | broadcom | 域外候选待补证 | — | 锁定源剩 0 个未匹配非广告域、1 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳 |
| cambridge | DOMAIN-SUFFIX | cambridge.org | cambridge | 域外候选待补证 | — | 锁定源剩 6 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 cam.ac.uk, cambridgeschoolshakespeare.com, cambridgedigital.net |
| canonical | DOMAIN-SUFFIX | canonical.com | canonical | 域外候选待补证 | — | 锁定源剩 0 个未匹配非广告域、3 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳 |
| canva | DOMAIN-SUFFIX | canva.com | canva | 域外候选待补证 | — | 锁定源剩 3 个未匹配非广告域、0 个引用；2 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 affinity.api.serifservices.com, affinity.studio, canvastatus.com |
| catchplay | DOMAIN-SUFFIX | catchplay.com | catchplay | 源内根域保留 | — | 未见源内新的未匹配专用域；另 1 个已由其他单项覆盖。保留现有边界不抢占 |
| cbs | DOMAIN-SUFFIX | cbs.com | cbs | 域外候选待补证 | — | 锁定源剩 28 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 cbscorporation.com, cbsi.com, cbsi.video |
| cerebras | DOMAIN-SUFFIX | cerebras.ai | cerebras | 源内根域保留 | — | 未见源内新的未匹配专用域；另 0 个已由其他单项覆盖。保留现有边界不抢占 |
| cern | DOMAIN-SUFFIX | cern.ch | cern | 域外候选待补证 | — | 锁定源剩 5 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 ams02.space, cixp.net, dotcernpilot.info |
| changyou | DOMAIN-SUFFIX | changyou.com | changyou | 域外候选待补证 | — | 锁定源剩 8 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 17173.com, 17173cdn.com, 1y.com |
| chinabroadnet | DOMAIN-SUFFIX | cbn.cn | chinabroadnet | 已补强 | 10099.com.cn | 已新增第一方文档或页面交叉证实的独立域/专用主机；详见前文 |
| chinamobile | DOMAIN-SUFFIX | chinamobile.com | chinamobile | 已补强 | 10086.cn | 已新增第一方文档或页面交叉证实的独立域/专用主机；详见前文 |
| chinatower | DOMAIN-SUFFIX | china-tower.com | chinatower | 域外候选待补证 | — | 锁定源剩 4 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 chinatowercom.cn, tower.com.cn, tower0788.com |
| ciweimao | DOMAIN-SUFFIX | ciweimao.com | ciweimao | 域外候选待补证 | — | 锁定源剩 2 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 hbooker.com, kuangxiangit.com |
| clarivate | DOMAIN-SUFFIX | clarivate.com | clarivate | 域外候选待补证 | — | 锁定源剩 2 个未匹配非广告域、1 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 webofknowledge.com, webofscience.com |
| clinicaltrials | DOMAIN-SUFFIX | clinicaltrials.gov | @clinicaltrials | 人工依据保留 | — | 原人工证据单后缀涵盖现有根域及子域；未发现已核实的新专用域 |
| cloudconvert | DOMAIN-SUFFIX | cloudconvert.com | cloudconvert | 源内根域保留 | — | 未见源内新的未匹配专用域；另 0 个已由其他单项覆盖。保留现有边界不抢占 |
| cloudflare-ipfs | DOMAIN-SUFFIX | cloudflare-ipfs.com | cloudflare-ipfs | 专项范围保留 | — | 仅 Cloudflare IPFS 入口，不能随平台扩大至通用边缘租户 |
| cnbc | DOMAIN-SUFFIX | cnbc.com | cnbc | 域外候选待补证 | — | 锁定源剩 2 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 cnbccouncils.com, cnbcfm.com |
| codecademy | DOMAIN-SUFFIX | codecademy.com | codecademy | 源内根域保留 | — | 未见源内新的未匹配专用域；另 0 个已由其他单项覆盖。保留现有边界不抢占 |
| codeforces | DOMAIN-SUFFIX | codeforces.com | codeforces | 源内根域保留 | — | 未见源内新的未匹配专用域；另 0 个已由其他单项覆盖。保留现有边界不抢占 |
| coolapk | DOMAIN-SUFFIX | coolapk.com | coolapk | 域外候选待补证 | — | 锁定源剩 2 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 coolapkmarket.com, coolapkmarket.net |
| cowtransfer | DOMAIN-SUFFIX | cowtransfer.com | cowtransfer | 域外候选待补证 | — | 锁定源剩 2 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 c-t.work, cowcs.com |
| crossref | DOMAIN-SUFFIX | crossref.org | @crossref | 人工依据保留 | — | 原人工证据单后缀涵盖现有根域及子域；未发现已核实的新专用域 |
| curseforge | DOMAIN-SUFFIX | curseforge.com | curseforge | 已补强 | forgecdn.net | 已新增第一方文档或页面交叉证实的独立域/专用主机；详见前文 |
| dailymotion | DOMAIN-SUFFIX | dailymotion.com | dailymotion | 已补强 | dmcdn.net | 已新增第一方文档或页面交叉证实的独立域/专用主机；详见前文 |
| dangdang | DOMAIN-SUFFIX | dangdang.com | dangdang | 域外候选待补证 | — | 锁定源剩 1 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 ddimg.cn |
| dart | DOMAIN-SUFFIX | dart.dev | dart | 已补强 | dartpad.dev | 已新增第一方文档或页面交叉证实的独立域/专用主机；详见前文 |
| dedao | DOMAIN-SUFFIX | dedao.cn | dedao | 域外候选待补证 | — | 锁定源剩 9 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 biji.com, ddmogo.com, igetget.cn |
| deezer | DOMAIN-SUFFIX | deezer.com | deezer | 域外候选待补证 | — | 锁定源剩 1 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 dzcdn.net |
| digitalocean | DOMAIN-SUFFIX | digitalocean.com | digitalocean | 已补强 | do.co | 已新增第一方文档或页面交叉证实的独立域/专用主机；详见前文 |
| discoveryplus | DOMAIN-SUFFIX | discoveryplus.com | discoveryplus | 域外候选待补证 | — | 锁定源剩 2 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 content-ause1-ur-discovery1.uplynk.com, disco-api.com |
| dribbble | DOMAIN-SUFFIX | dribbble.com | dribbble | 域外候选待补证 | — | 锁定源剩 1 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 drbl.in |
| dw | DOMAIN-SUFFIX | dw.com | dw | 域外候选待补证 | — | 锁定源剩 1 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 =deutschewelle.h-cdn.com |
| eastmoney | DOMAIN-SUFFIX | eastmoney.com | eastmoney | 已补强 | dfcfw.com | 已新增第一方文档或页面交叉证实的独立域/专用主机；详见前文 |
| edx | DOMAIN-SUFFIX | edx.org | edx | 域外候选待补证 | — | 锁定源剩 1 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 edx-cdn.org |
| electron | DOMAIN-SUFFIX | electronjs.org | electron | 源内根域保留 | — | 未见源内新的未匹配专用域；另 0 个已由其他单项覆盖。保留现有边界不抢占 |
| emojipedia | DOMAIN-SUFFIX | emojipedia.org | emojipedia | 域外候选待补证 | — | 锁定源剩 3 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 worldemojiawards.com, worldemojiday.com, xn--yt8h.la |
| evernote | DOMAIN-SUFFIX | evernote.com | evernote | 源内根域保留 | — | 未见源内新的未匹配专用域；另 0 个已由其他单项覆盖。保留现有边界不抢占 |
| fcbox | DOMAIN-SUFFIX | fcbox.com | fcbox | 域外候选待补证 | — | 锁定源剩 1 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 fcboxmall.com |
| feedly | DOMAIN-SUFFIX | feedly.com | feedly | 源内根域保留 | — | 未见源内新的未匹配专用域；另 0 个已由其他单项覆盖。保留现有边界不抢占 |
| figma | DOMAIN-SUFFIX | figma.com | figma | 源内根域保留 | — | 未见源内新的未匹配专用域；另 0 个已由其他单项覆盖。保留现有边界不抢占 |
| flatpak | DOMAIN-SUFFIX | flatpak.org | flatpak | 域外候选待补证 | — | 锁定源剩 1 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 flathub.org |
| flowus | DOMAIN-SUFFIX | flowus.cn | flowus | 域外候选待补证 | — | 锁定源剩 1 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 allflow.cn |
| fontawesome | DOMAIN-SUFFIX | fontawesome.com | fontawesome | 域外候选待补证 | — | 锁定源剩 1 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 fortawesome.com |
| formula1 | DOMAIN-SUFFIX | formula1.com | formula1 | 域外候选待补证 | — | 锁定源剩 2 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 f1.com, f1tv.com |
| freecodecamp | DOMAIN-SUFFIX | freecodecamp.org | freecodecamp | 源内根域保留 | — | 未见源内新的未匹配专用域；另 0 个已由其他单项覆盖。保留现有边界不抢占 |
| ft | DOMAIN-SUFFIX | ft.com | ft | 域外候选待补证 | — | 锁定源剩 21 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 agendaweek.com, excedo.com, exec-appointments.com |
| gamersky | DOMAIN-SUFFIX | gamersky.com | gamersky | 源内根域保留 | — | 未见源内新的未匹配专用域；另 0 个已由其他单项覆盖。保留现有边界不抢占 |
| gandi | DOMAIN-SUFFIX | gandi.net | gandi | 源内根域保留 | — | 未见源内新的未匹配专用域；另 0 个已由其他单项覆盖。保留现有边界不抢占 |
| ganji | DOMAIN-SUFFIX | ganji.com | ganji | 域外候选待补证 | — | 锁定源剩 3 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 58ganji.com, 58ganji-corp.com, ganjistatic1.com |
| gmail | DOMAIN-SUFFIX | gmail.com | google | 域外候选待补证 | — | 锁定源剩 518 个未匹配非广告域、18 个引用；60 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 google.ad, google.ae, google.al |
| goodreads | DOMAIN-SUFFIX | goodreads.com | goodreads | 域外候选待补证 | — | 锁定源剩 1 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 gr-assets.com |
| google-meet | DOMAIN | meet.google.com | @google-meet | 已补强 | =meetings.googleapis.com, =stream.meet.google.com, =meet.turns.goog, =workspace.turns.goog | 已新增第一方文档或页面交叉证实的独立域/专用主机；详见前文 |
| google-news | DOMAIN | news.google.com | @google-news | 精确边界保留 | — | 产品入口精确匹配；共享账号、API 或资源域不可仅凭关联划归 |
| google-trust-services | DOMAIN-SUFFIX | pki.goog | google-trust-services | 专项范围保留 | — | 证书验证服务，其他通用 Google 主机不因同公司归入 |
| groq | DOMAIN-SUFFIX | groq.com | groq | 源内根域保留 | — | 未见源内新的未匹配专用域；另 0 个已由其他单项覆盖。保留现有边界不抢占 |
| hainanairlines | DOMAIN-SUFFIX | hainanairlines.com | hainanairlines | 域外候选待补证 | — | 锁定源剩 3 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 hnacargo.com, hnair.com, 10044.cn |
| hamivideo | DOMAIN | hamivideo.hinet.net | hamivideo | 已补强 | =apl-hamivideo.cdn.hinet.net, =static-hamivideo.cdn.hinet.net, =static-hamivideo2.cdn.hinet.net | 已新增第一方文档或页面交叉证实的独立域/专用主机；详见前文 |
| hashicorp | DOMAIN-SUFFIX | hashicorp.com | hashicorp | 已补强 | nomadproject.io, terraform.io, vaultproject.io, vagrantup.com | 已新增第一方文档或页面交叉证实的独立域/专用主机；详见前文 |
| haskell | DOMAIN-SUFFIX | haskell.org | haskell | 域外候选待补证 | — | 锁定源剩 2 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 haskellstack.org, stackage.org |
| haveibeenpwned | DOMAIN-SUFFIX | haveibeenpwned.com | haveibeenpwned | 已补强 | =api.pwnedpasswords.com | 已新增第一方文档或页面交叉证实的独立域/专用主机；详见前文 |
| hcaptcha | DOMAIN-SUFFIX | hcaptcha.com | hcaptcha | 域外候选待补证 | — | 锁定源剩 2 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 botstop.com, hcaptchastatus.com |
| hikvision | DOMAIN-SUFFIX | hikvision.com | hikvision | 域外候选待补证 | — | 锁定源剩 7 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 hik-cloud.com, hik-express.com, hikiot.com |
| hinet | DOMAIN-SUFFIX | hinet.net | hinet | 域外候选待补证 | — | 锁定源剩 4 个未匹配非广告域、1 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 cht.com.tw, chtf.org.tw, emome.net |
| hisense | DOMAIN-SUFFIX | hisense.com | hisense | 域外候选待补证 | — | 锁定源剩 7 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 hisense-home.com, hisensehitachi.com, hisensekf.com |
| hketgroup | DOMAIN-SUFFIX | hketgroup.com | hketgroup | 域外候选待补证 | — | 锁定源剩 12 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 apexprint.com.hk, eprc.com.hk, etbc.com.hk |
| hkt | DOMAIN-SUFFIX | hkt.com | hkt | 域外候选待补证 | — | 锁定源剩 11 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 1010.com.hk, esmarthealth.com, hkcsl.com |
| homebrew | DOMAIN-SUFFIX | brew.sh | homebrew | 域外候选待补证 | — | 锁定源剩 1 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 =homebrew.bintray.com |
| hongkongpost | DOMAIN-SUFFIX | hongkongpost.gov.hk | hongkongpost | 域外候选待补证 | — | 锁定源剩 1 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 ecert.gov.hk |
| hpe | DOMAIN-SUFFIX | hpe.com | hpe | 域外候选待补证 | — | 锁定源剩 14 个未匹配非广告域、0 个引用；1 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 greenlakeaas.com, greenlakehybridcloud.com, hewlett-packard.asia |
| hujiang | DOMAIN-SUFFIX | hujiang.com | hujiang | 域外候选待补证 | — | 锁定源剩 4 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 cctalk.com, hjapi.com, hjfile.cn |
| humblebundle | DOMAIN-SUFFIX | humblebundle.com | humblebundle | 源内根域保留 | — | 未见源内新的未匹配专用域；另 1 个已由其他单项覆盖。保留现有边界不抢占 |
| hurricaneelectric | DOMAIN-SUFFIX | he.net | hurricaneelectric | 源内根域保留 | — | 未见源内新的未匹配专用域；另 0 个已由其他单项覆盖。保留现有边界不抢占 |
| huya | DOMAIN-SUFFIX | huya.com | huya | 域外候选待补证 | — | 锁定源剩 1 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 msstatic.com |
| iflytek | DOMAIN-SUFFIX | iflytek.com | iflytek | 域外候选待补证 | — | 锁定源剩 10 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 iflyink.com, iflyrec.com, iflysec.com |
| iina | DOMAIN-SUFFIX | iina.io | iina | 源内根域保留 | — | 未见源内新的未匹配专用域；另 0 个已由其他单项覆盖。保留现有边界不抢占 |
| inoreader | DOMAIN-SUFFIX | inoreader.com | inoreader | 源内根域保留 | — | 未见源内新的未匹配专用域；另 0 个已由其他单项覆盖。保留现有边界不抢占 |
| ipip | DOMAIN-SUFFIX | ipip.net | ipip | 域外候选待补证 | — | 锁定源剩 1 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 myip.la |
| itiger | DOMAIN-SUFFIX | itiger.com | itiger | 域外候选待补证 | — | 锁定源剩 8 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 itigergrowth.com, itigergrowtha.com, itigerup.com |
| jama | DOMAIN-SUFFIX | jamanetwork.com | @jama | 人工依据保留 | — | 原人工证据单后缀涵盖现有根域及子域；未发现已核实的新专用域 |
| kernel | DOMAIN-SUFFIX | kernel.org | kernel | 源内根域保留 | — | 未见源内新的未匹配专用域；另 0 个已由其他单项覆盖。保留现有边界不抢占 |
| khanacademy | DOMAIN-SUFFIX | khanacademy.org | khanacademy | 已补强 | kastatic.org, kasandbox.org | 已新增第一方文档或页面交叉证实的独立域/专用主机；详见前文 |
| kick | DOMAIN-SUFFIX | kick.com | kick | 源内根域保留 | — | 未见源内新的未匹配专用域；另 0 个已由其他单项覆盖。保留现有边界不抢占 |
| kuaidi100 | DOMAIN-SUFFIX | kuaidi100.com | kuaidi100 | 域外候选待补证 | — | 锁定源剩 3 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 ckd.im, kd100.com, kuaidilab.com |
| kubernetes | DOMAIN-SUFFIX | kubernetes.io | kubernetes | 已补强 | k8s.io | 已新增第一方文档或页面交叉证实的独立域/专用主机；详见前文 |
| kuwo | DOMAIN-SUFFIX | kuwo.cn | kuwo | 域外候选待补证 | — | 锁定源剩 2 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 koowo.cn, koowo.com |
| lagou | DOMAIN-SUFFIX | lagou.com | lagou | 域外候选待补证 | — | 锁定源剩 1 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 lgstatic.com |
| lancet | DOMAIN-SUFFIX | thelancet.com | @lancet | 人工依据保留 | — | 原人工证据单后缀涵盖现有根域及子域；未发现已核实的新专用域 |
| lanzou | DOMAIN-SUFFIX | lanzou.com | lanzou | 域外候选待补证 | — | 锁定源剩 27 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 baidupan.com, ilanzou.com, lanosso.com |
| lastfm | DOMAIN | lastfm.freetls.fastly.net | lastfm | 已补强 | last.fm, =ws.audioscrobbler.com | 已新增第一方文档或页面交叉证实的独立域/专用主机；详见前文 |
| le | DOMAIN-SUFFIX | le.com | le | 域外候选待补证 | — | 锁定源剩 8 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 leautolink.com, lecloud.com, lecloudapi.com |
| lg | DOMAIN-SUFFIX | lg.com | lg | 已补强 | lge.com | 已新增第一方文档或页面交叉证实的独立域/专用主机；详见前文 |
| lianjia | DOMAIN-SUFFIX | lianjia.com | lianjia | 域外候选待补证 | — | 锁定源剩 4 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 ljcdn.com, beckyroom.com, bkzhibo.com |
| liepin | DOMAIN-SUFFIX | liepin.com | liepin | 域外候选待补证 | — | 锁定源剩 2 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 lietou.com, lietou-static.com |
| lihkg | DOMAIN-SUFFIX | lihkg.com | lihkg | 域外候选待补证 | — | 锁定源剩 1 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 lih.kg |
| linux | DOMAIN-SUFFIX | linux.org | linux | 源内根域保留 | — | 未见源内新的未匹配专用域；另 0 个已由其他单项覆盖。保留现有边界不抢占 |
| litv | DOMAIN-SUFFIX | litv.tv | litv | 域外候选待补证 | — | 锁定源剩 1 个未匹配非广告域、0 个引用；9 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 ofiii.com |
| lkcoffee | DOMAIN-SUFFIX | lkcoffee.com | lkcoffee | 域外候选待补证 | — | 锁定源剩 2 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 luckincoffeecdn.com, yyds.co |
| lowiro | DOMAIN-SUFFIX | lowiro.com | lowiro | 源内根域保留 | — | 未见源内新的未匹配专用域；另 0 个已由其他单项覆盖。保留现有边界不抢占 |
| mailcom | DOMAIN-SUFFIX | mail.com | mailcom | 域外候选待补证 | — | 锁定源剩 3 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 ui-portal.de, uicdn.com, uimserv.net |
| mainichi | DOMAIN-SUFFIX | mainichi.jp | mainichi | 域外候选待补证 | — | 锁定源剩 9 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 machigoto.jp, mainichi-athletepartners.jp, mainichibooks.com |
| masterclass | DOMAIN-SUFFIX | masterclass.com | masterclass | 源内根域保留 | — | 未见源内新的未匹配专用域；另 0 个已由其他单项覆盖。保留现有边界不抢占 |
| messenger | DOMAIN-SUFFIX | messenger.com | messenger | 域外候选待补证 | — | 锁定源剩 3 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 fbmessenger.com, m.me, nbabot.net |
| metacritic | DOMAIN-SUFFIX | metacritic.com | metacritic | 源内根域保留 | — | 未见源内新的未匹配专用域；另 0 个已由其他单项覆盖。保留现有边界不抢占 |
| midjourney | DOMAIN-SUFFIX | midjourney.com | @midjourney | 人工依据保留 | — | 原人工证据单后缀涵盖现有根域及子域；未发现已核实的新专用域 |
| mikrotik | DOMAIN-SUFFIX | mikrotik.com | mikrotik | 已补强 | routerboard.com | 已新增第一方文档或页面交叉证实的独立域/专用主机；详见前文 |
| mistral | DOMAIN-SUFFIX | mistral.ai | @mistral | 人工依据保留 | — | 原人工证据单后缀涵盖现有根域及子域；未发现已核实的新专用域 |
| modrinth | DOMAIN-SUFFIX | modrinth.com | modrinth | 源内根域保留 | — | 未见源内新的未匹配专用域；另 0 个已由其他单项覆盖。保留现有边界不抢占 |
| mojang | DOMAIN-SUFFIX | mojang.com | mojang | 域外候选待补证 | — | 锁定源剩 5 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 callersbane.com, minecraft-services.net, minecraft.net |
| musixmatch | DOMAIN-SUFFIX | musixmatch.com | musixmatch | 域外候选待补证 | — | 锁定源剩 1 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 mxmcdn.net |
| mytvsuper | DOMAIN-SUFFIX | mytvsuper.com | mytvsuper | 源内根域保留 | — | 未见源内新的未匹配专用域；另 0 个已由其他单项覆盖。保留现有边界不抢占 |
| nature | DOMAIN-SUFFIX | nature.com | @nature | 人工依据保留 | — | 原人工证据单后缀涵盖现有根域及子域；未发现已核实的新专用域 |
| nbcuniversal | DOMAIN-SUFFIX | nbcuniversal.com | nbcuniversal | 域外候选待补证 | — | 锁定源剩 32 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 nbcudigitaladops.com, nbcuni.com, nbcunicareers.com |
| nccn | DOMAIN-SUFFIX | nccn.org | @nccn | 人工依据保留 | — | 原人工证据单后缀涵盖现有根域及子域；未发现已核实的新专用域 |
| nexusmods | DOMAIN-SUFFIX | nexusmods.com | nexusmods | 已补强 | =files.nexus-cdn.com | 已新增第一方文档或页面交叉证实的独立域/专用主机；详见前文 |
| nga | DOMAIN-SUFFIX | nga.cn | nga | 域外候选待补证 | — | 锁定源剩 3 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 178.com, ngabbs.com, ngacn.cc |
| nodejs | DOMAIN-SUFFIX | nodejs.org | nodejs | 源内根域保留 | — | 未见源内新的未匹配专用域；另 0 个已由其他单项覆盖。保留现有边界不抢占 |
| nytimes | DOMAIN-SUFFIX | nytimes.com | nytimes | 域外候选待补证 | — | 锁定源剩 8 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 nyt.com, nyt.net, nytchina.com |
| okjike | DOMAIN-SUFFIX | okjike.com | okjike | 已补强 | jike.city, ruguoapp.com | 已新增第一方文档或页面交叉证实的独立域/专用主机；详见前文 |
| ollama | DOMAIN-SUFFIX | ollama.com | @ollama | 人工依据保留 | — | 原人工证据单后缀涵盖现有根域及子域；未发现已核实的新专用域 |
| openjsfoundation | DOMAIN-SUFFIX | openjsf.org | openjsfoundation | 域外候选待补证 | — | 锁定源剩 0 个未匹配非广告域、5 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳 |
| openrouter | DOMAIN-SUFFIX | openrouter.ai | @openrouter | 人工依据保留 | — | 原人工证据单后缀涵盖现有根域及子域；未发现已核实的新专用域 |
| openwrt | DOMAIN-SUFFIX | openwrt.org | openwrt | 域外候选待补证 | — | 锁定源剩 1 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 lede-project.org |
| orcid | DOMAIN-SUFFIX | orcid.org | @orcid | 人工依据保留 | — | 原人工证据单后缀涵盖现有根域及子域；未发现已核实的新专用域 |
| organicmaps | DOMAIN-SUFFIX | organicmaps.app | organicmaps | 已补强 | omaps.app | 已新增第一方文档或页面交叉证实的独立域/专用主机；详见前文 |
| oschina | DOMAIN-SUFFIX | oschina.net | oschina | 域外候选待补证 | — | 锁定源剩 0 个未匹配非广告域、1 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳 |
| oup | DOMAIN-SUFFIX | oup.com | oup | 域外候选待补证 | — | 锁定源剩 28 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 amamanualofstyle.com, anb.org, blackstonespoliceservice.com |
| patreon | DOMAIN-SUFFIX | patreon.com | patreon | 域外候选待补证 | — | 锁定源剩 3 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 patreoncommunity.com, patreonusercontent.com, =live-patreon-marketing.pantheonsite.io |
| pbs | DOMAIN-SUFFIX | pbs.org | pbs | 源内根域保留 | — | 未见源内新的未匹配专用域；另 0 个已由其他单项覆盖。保留现有边界不抢占 |
| pcdn | DOMAIN | pcdn.biliapi.net | @pcdn | 专项范围保留 | — | 精确广告、追踪或调度主机为预定范围；不扩大拦截 |
| pocketcasts | DOMAIN-SUFFIX | pocketcasts.com | pocketcasts | 已补强 | pca.st | 已新增第一方文档或页面交叉证实的独立域/专用主机；详见前文 |
| pptv | DOMAIN-SUFFIX | pptv.com | pptv | 域外候选待补证 | — | 锁定源剩 2 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 pplive.cn, pplive.com |
| proquest | DOMAIN-SUFFIX | proquest.com | proquest | 域外候选待补证 | — | 锁定源剩 1 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 serialssolutions.com |
| ptt | DOMAIN-SUFFIX | ptt.cc | ptt | 域外候选待补证 | — | 锁定源剩 2 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 ptt2.cc, ptt3.cc |
| pubg | DOMAIN-SUFFIX | pubg.com | pubg | 域外候选待补证 | — | 锁定源剩 3 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 kraftonde.com, playbattlegrounds.com, =pubg1.battleye.com |
| python | DOMAIN-SUFFIX | python.org | python | 域外候选待补证 | — | 锁定源剩 4 个未匹配非广告域、0 个引用；1 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 pycon.org, pypa.io, pypi.io |
| qcc | DOMAIN-SUFFIX | qcc.com | qcc | 域外候选待补证 | — | 锁定源剩 1 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 qichacha.com |
| qimao | DOMAIN-SUFFIX | qimao.com | qimao | 域外候选待补证 | — | 锁定源剩 5 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 jiuyue919.com, qm989.com, qmniu.com |
| qingcloud | DOMAIN-SUFFIX | qingcloud.com | qingcloud | 域外候选待补证 | — | 锁定源剩 5 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 frontwize.com, qingcache.com, qingstor.com |
| qingtingfm | DOMAIN-SUFFIX | qingtingfm.com | qingtingfm | 已补强 | qingting.fm | 已新增第一方文档或页面交叉证实的独立域/专用主机；详见前文 |
| qixin | DOMAIN-SUFFIX | qixin.com | qixin | 源内根域保留 | — | 未见源内新的未匹配专用域；另 0 个已由其他单项覆盖。保留现有边界不抢占 |
| radiko | DOMAIN-SUFFIX | radiko.jp | radiko | 域外候选待补证 | — | 锁定源剩 2 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 radiko-cf.com, smartstream.ne.jp |
| radiopaedia | DOMAIN-SUFFIX | radiopaedia.org | @radiopaedia | 人工依据保留 | — | 原人工证据单后缀涵盖现有根域及子域；未发现已核实的新专用域 |
| redis | DOMAIN-SUFFIX | redis.io | redis | 已补强 | redislabs.com | 已新增第一方文档或页面交叉证实的独立域/专用主机；详见前文 |
| replit | DOMAIN-SUFFIX | replit.com | @replit | 人工依据保留 | — | 原人工证据单后缀涵盖现有根域及子域；未发现已核实的新专用域 |
| rockstar | DOMAIN-SUFFIX | rockstargames.com | rockstar | 已补强 | rockstarnorth.com | 已新增第一方文档或页面交叉证实的独立域/专用主机；详见前文 |
| roku | DOMAIN-SUFFIX | roku.com | roku | 域外候选待补证 | — | 锁定源剩 5 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 fandango.com, mgo.com, mgo-images.com |
| rsna | DOMAIN-SUFFIX | rsna.org | @rsna | 人工依据保留 | — | 原人工证据单后缀涵盖现有根域及子域；未发现已核实的新专用域 |
| rsshub | DOMAIN-SUFFIX | rsshub.app | rsshub | 源内根域保留 | — | 未见源内新的未匹配专用域；另 0 个已由其他单项覆盖。保留现有边界不抢占 |
| ruanmei | DOMAIN-SUFFIX | ruanmei.com | ruanmei | 域外候选待补证 | — | 锁定源剩 8 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 6655.com, cooldock.com, ithome.com |
| runway | DOMAIN-SUFFIX | runwayml.com | @runway | 人工依据保留 | — | 原人工证据单后缀涵盖现有根域及子域；未发现已核实的新专用域 |
| rust-crates | DOMAIN-SUFFIX | crates.io | @rust-crates | 人工依据保留 | — | 原人工证据单后缀涵盖现有根域及子域；未发现已核实的新专用域 |
| science | DOMAIN-SUFFIX | science.org | @science | 人工依据保留 | — | 原人工证据单后缀涵盖现有根域及子域；未发现已核实的新专用域 |
| scmp | DOMAIN-SUFFIX | scmp.com | scmp | 域外候选待补证 | — | 锁定源剩 1 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 i-scmp.com |
| sectigo | DOMAIN-SUFFIX | sectigo.com | sectigo | 域外候选待补证 | — | 锁定源剩 18 个未匹配非广告域、0 个引用；2 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 enterprisessl.com, hackerguardian.com, instantssl.com |
| segmentfault | DOMAIN-SUFFIX | segmentfault.com | segmentfault | 域外候选待补证 | — | 锁定源剩 1 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 sifou.com |
| sf-express | DOMAIN-SUFFIX | sf-express.com | sf-express | 域外候选待补证 | — | 锁定源剩 14 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 feng1.com, ibobscs.com, rongechain.com |
| shanbay | DOMAIN-SUFFIX | shanbay.com | shanbay | 域外候选待补证 | — | 锁定源剩 1 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 baydn.com |
| skillshare | DOMAIN-SUFFIX | skillshare.com | skillshare | 源内根域保留 | — | 未见源内新的未匹配专用域；另 0 个已由其他单项覆盖。保留现有边界不抢占 |
| skyworth | DOMAIN-SUFFIX | skyworth.com | skyworth | 域外候选待补证 | — | 锁定源剩 6 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 skyworthbox.com, skyworthdigital.com, skyworthiot.com |
| smartone | DOMAIN-SUFFIX | smartone.com | smartone | 域外候选待补证 | — | 锁定源剩 14 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 barkadahansasmartone.com, healthreach.hk, hkcircleapp.com |
| snapcraft | DOMAIN-SUFFIX | snapcraft.io | snapcraft | 域外候选待补证 | — | 锁定源剩 1 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 snapstore.io |
| sohu | DOMAIN-SUFFIX | sohu.com | sohu | 域外候选待补证 | — | 锁定源剩 7 个未匹配非广告域、1 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 focus-img.cn, focus.cn, itc.cn |
| sonypictures | DOMAIN-SUFFIX | sonypictures.com | sonypictures | 域外候选待补证 | — | 锁定源剩 13 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 imageworks.com, motionpictureser.com, playshow.io |
| sourcehut | DOMAIN-SUFFIX | sourcehut.org | sourcehut | 域外候选待补证 | — | 锁定源剩 1 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 sr.ht |
| squareup | DOMAIN-SUFFIX | squareup.com | squareup | 已补强 | sellercommunity.com | 已新增第一方文档或页面交叉证实的独立域/专用主机；详见前文 |
| stage1st | DOMAIN-SUFFIX | stage1st.com | stage1st | 域外候选待补证 | — | 锁定源剩 1 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 saraba1st.com |
| standardchartered | DOMAIN-SUFFIX | standardchartered.com | standardchartered | 已补强 | sc.com | 已新增第一方文档或页面交叉证实的独立域/专用主机；详见前文 |
| starplus | DOMAIN-SUFFIX | starplus.com | starplus | 域外候选待补证 | — | 锁定源剩 5 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 starott.com, star.api.edge.bamgrid.com, star.connections.edge.bamgrid.com |
| startpage | DOMAIN-SUFFIX | startpage.com | startpage | 域外候选待补证 | — | 锁定源剩 1 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 ixquick.com |
| swift | DOMAIN-SUFFIX | swift.org | swift | 域外候选待补证 | — | 锁定源剩 3 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 appleswift.com, swiftui.cn, swiftui.com.cn |
| take-two | DOMAIN-SUFFIX | take2games.com | take-two | 域外候选待补证 | — | 锁定源剩 0 个未匹配非广告域、3 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳 |
| talkatone | DOMAIN-SUFFIX | talkatone.com | talkatone | 域外候选待补证 | — | 锁定源剩 7 个未匹配非广告域、0 个引用；1 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 agkn.com, inmobi.com, ip-api.com |
| target | DOMAIN-SUFFIX | target.com | target | 域外候选待补证 | — | 锁定源剩 1 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 targetimg1.com |
| taylorfrancis | DOMAIN-SUFFIX | taylorfrancis.com | taylorfrancis | 已补强 | taylorandfrancis.com | 已新增第一方文档或页面交叉证实的独立域/专用主机；详见前文 |
| techpowerup | DOMAIN-SUFFIX | techpowerup.com | techpowerup | 域外候选待补证 | — | 锁定源剩 1 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 tpucdn.com |
| ted | DOMAIN-SUFFIX | ted.com | ted | 域外候选待补证 | — | 锁定源剩 1 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 tedcdn.com |
| testflight | DOMAIN | testflight.apple.com | @testflight | 精确边界保留 | — | 产品入口精确匹配；共享账号、API 或资源域不可仅凭关联划归 |
| theguardian | DOMAIN-SUFFIX | theguardian.com | theguardian | 域外候选待补证 | — | 锁定源剩 8 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 dev-guardianapis.com, dev-theguardian.com, gu-web.net |
| tianyancha | DOMAIN-SUFFIX | tianyancha.com | tianyancha | 域外候选待补证 | — | 锁定源剩 1 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 jindidata.com |
| tidal | DOMAIN-SUFFIX | tidal.com | tidal | 域外候选待补证 | — | 锁定源剩 2 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 tidalhifi.com, wimpmusic.com |
| tmtpost | DOMAIN-SUFFIX | tmtpost.com | tmtpost | 域外候选待补证 | — | 锁定源剩 7 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 chaindd.com, 72whys.com, checkzeit.com |
| tracking-mi | DOMAIN | tracking.miui.com | xiaomi | 专项范围保留 | — | 精确广告、追踪或调度主机为预定范围；不扩大拦截 |
| tracking-sohu | DOMAIN | track.sohu.com | sohu | 专项范围保留 | — | 精确广告、追踪或调度主机为预定范围；不扩大拦截 |
| tumblr | DOMAIN-SUFFIX | tumblr.com | tumblr | 源内根域保留 | — | 未见源内新的未匹配专用域；另 0 个已由其他单项覆盖。保留现有边界不抢占 |
| tvdb | DOMAIN-SUFFIX | thetvdb.com | tvdb | 源内根域保留 | — | 未见源内新的未匹配专用域；另 0 个已由其他单项覆盖。保留现有边界不抢占 |
| udacity | DOMAIN-SUFFIX | udacity.com | udacity | 源内根域保留 | — | 未见源内新的未匹配专用域；另 0 个已由其他单项覆盖。保留现有边界不抢占 |
| udio | DOMAIN-SUFFIX | udio.com | @udio | 人工依据保留 | — | 原人工证据单后缀涵盖现有根域及子域；未发现已核实的新专用域 |
| unity | DOMAIN-SUFFIX | unity.com | unity | 已补强 | unity3d.com | 已新增第一方文档或页面交叉证实的独立域/专用主机；详见前文 |
| unitychina | DOMAIN-SUFFIX | unitychina.cn | unitychina | 已补强 | unity.cn | 已新增第一方文档或页面交叉证实的独立域/专用主机；详见前文 |
| upai | DOMAIN-SUFFIX | upai.com | upai | 域外候选待补证 | — | 锁定源剩 5 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 aicdn.com, upaiyun.com, upcdn.net |
| uptodate | DOMAIN-SUFFIX | uptodate.com | @uptodate | 人工依据保留 | — | 原人工证据单后缀涵盖现有根域及子域；未发现已核实的新专用域 |
| v2ex | DOMAIN-SUFFIX | v2ex.com | @v2ex | 人工依据保留 | — | 原人工证据单后缀涵盖现有根域及子域；未发现已核实的新专用域 |
| voxmedia | DOMAIN-SUFFIX | voxmedia.com | voxmedia | 域外候选待补证 | — | 锁定源剩 15 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 cstatic.net, curbed.com, eater.com |
| vultr | DOMAIN-SUFFIX | vultr.com | vultr | 源内根域保留 | — | 未见源内新的未匹配专用域；另 0 个已由其他单项覆盖。保留现有边界不抢占 |
| wanfang | DOMAIN-SUFFIX | wanfangdata.com.cn | wanfang | 已补强 | wf.pub | 已新增第一方文档或页面交叉证实的独立域/专用主机；详见前文 |
| wangsu | DOMAIN-SUFFIX | wangsu.com | wangsu | 域外候选待补证 | — | 锁定源剩 28 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 51cdn.com, 8686c.com, cdn20.com |
| wanmei | DOMAIN-SUFFIX | wanmei.com | wanmei | 域外候选待补证 | — | 锁定源剩 13 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 laohu.com, pwrd.com, wmsj.cn |
| webnovel | DOMAIN-SUFFIX | webnovel.com | webnovel | 源内根域保留 | — | 未见源内新的未匹配专用域；另 0 个已由其他单项覆盖。保留现有边界不抢占 |
| wechatpay | DOMAIN-SUFFIX | wechatpay.cn | tencent | 专项范围保留 | — | 仅微信支付明确专属范围，不吸收整个腾讯或微信 |
| weixin | DOMAIN-SUFFIX | weixin.qq.com | @weixin | 人工依据保留 | — | 原人工证据单后缀涵盖现有根域及子域；未发现已核实的新专用域 |
| westerndigital | DOMAIN-SUFFIX | westerndigital.com | westerndigital | 域外候选待补证 | — | 锁定源剩 22 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 g-technology.com, sandisk.ae, sandisk.it |
| wikihow | DOMAIN-SUFFIX | wikihow.com | wikihow | 源内根域保留 | — | 未见源内新的未匹配专用域；另 0 个已由其他单项覆盖。保留现有边界不抢占 |
| windy | DOMAIN-SUFFIX | windy.com | windy | 源内根域保留 | — | 未见源内新的未匹配专用域；另 0 个已由其他单项覆盖。保留现有边界不抢占 |
| wise | DOMAIN-SUFFIX | wise.com | wise | 已补强 | transferwise.com | 已新增第一方文档或页面交叉证实的独立域/专用主机；详见前文 |
| wolai | DOMAIN-SUFFIX | wolai.com | wolai | 域外候选待补证 | — | 锁定源剩 2 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 wol.tv, wostatic.cn |
| wwe | DOMAIN-SUFFIX | wwe.com | wwe | 域外候选待补证 | — | 锁定源剩 1 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 wwe9.com |
| xiaoheihe | DOMAIN-SUFFIX | xiaoheihe.cn | xiaoheihe | 域外候选待补证 | — | 锁定源剩 7 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 1xhh.cn, accxiaoheihe.com, chat.top |
| ximalaya | DOMAIN-SUFFIX | ximalaya.com | ximalaya | 域外候选待补证 | — | 锁定源剩 1 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 xmcdn.com |
| xueersi | DOMAIN-SUFFIX | xueersi.com | xueersi | 域外候选待补证 | — | 锁定源剩 14 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 100tal.com, aoshu.com, eduu.com |
| xueqiu | DOMAIN-SUFFIX | xueqiu.com | xueqiu | 域外候选待补证 | — | 锁定源剩 4 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 aiganggu.com, danjuanfunds.com, imedao.com |
| yomiuri | DOMAIN-SUFFIX | yomiuri.co.jp | yomiuri | 域外候选待补证 | — | 锁定源剩 12 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 chuokoron.jp, fujinkoron.jp, hochi.news |
| youtube-music | DOMAIN | music.youtube.com | @youtube-music | 精确边界保留 | — | 产品入口精确匹配；共享账号、API 或资源域不可仅凭关联划归 |
| yto-express | DOMAIN-SUFFIX | ytoexpress.com | yto-express | 域外候选待补证 | — | 锁定源剩 42 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 gpall.cn, gpall.net, kjwugx.com |
| yuanfudao | DOMAIN-SUFFIX | yuanfudao.com | yuanfudao | 域外候选待补证 | — | 锁定源剩 11 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 banmaaike.com, xiaoyuankousuan.com, ybccode.com |
| yuewen | DOMAIN-SUFFIX | yuewen.com | yuewen | 域外候选待补证 | — | 锁定源剩 20 个未匹配非广告域、1 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 aireads.cn, chatdrama.cn, chatdrama.net |
| zendesk | DOMAIN-SUFFIX | zendesk.com | zendesk | 已补强 | =static.zdassets.com | 已新增第一方文档或页面交叉证实的独立域/专用主机；详见前文 |
| ziroom | DOMAIN-SUFFIX | ziroom.com | ziroom | 域外候选待补证 | — | 锁定源剩 1 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 ziroomapartment.com |
| zotero | DOMAIN-SUFFIX | zotero.org | zotero | 源内根域保留 | — | 未见源内新的未匹配专用域；另 0 个已由其他单项覆盖。保留现有边界不抢占 |
| zte | DOMAIN-SUFFIX | zte.com.cn | zte | 域外候选待补证 | — | 锁定源剩 6 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 nubia.cn, nubia.com, redmagic.com |
| zynga | DOMAIN-SUFFIX | zynga.com | zynga | 域外候选待补证 | — | 锁定源剩 2 个未匹配非广告域、0 个引用；0 个已由其他单项覆盖。未证实归属同服务不递归采纳；样例 zyngaplayersupport.com, zyngapoker.com |
