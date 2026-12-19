# 3.0 基线后的覆盖复核（3.1 发布前记录）

本页保留 3.1 发布前的深度核验及候选语境；现用版本见 [正式验收](AUDIT.md)，未完成证据项目仍需持续维护。

基准 v3.0.0，1200 独立项中 411 项只有一条匹配：397 个后缀、14 个精确主机。整域后缀足以覆盖该域下接口，必须以业务证据判断是否扩展。设备测试仍待实测。本次候选目标 1300 个独立服务，先补现有深度，新增与组合同步。以下记录不表示正式发布。

## 医学影像
- Orthanc：官方文档与下载库位于 orthanc.uclouvain.be，补精确主机。保留 orthanc-server.com；大学域名和其他子域不纳入。证据见人工来源，增加正反例。
- 3D Slicer：官方开发发布流程和支持记录确认 Slicer 专属 CDash dashboard/扩展构建入口，补精确 slicer.cdash.org。共享 CDash 主域与邻近其他项目不纳入。
- RSNA：官方网站及期刊地址 pubs.rsna.org、radiology.rsna.org 均由 rsna.org 后缀覆盖；RadiologyInfo 独立保持。证据 https://www.rsna.org/journals 及官方期刊目录，未发现需单独扩展的已核域名。
- ACR：官方隐私政策与登录帮助明确 sso.acr.org 等子域，原 acr.org 已覆盖；Okta 共享基础设施不纳入。证据 https://www.acr.org/Data-and-Privacy-Policy 、 https://prod.acr.org/Log-In-Help-Center/Reset-Your-Password 。
- OHIF：官方网站、文档和公共 Viewer 均在 ohif.org 下；部署文档确认私有或共享的 DICOM 归档及数据接口由使用者另行管理。本项目不添加私服或共享服务根域。证据 https://docs.ohif.org/deployment/ 、 https://ohif.org/ 。

14 个精确单项中，11 个广告/跟踪/PCDN 类专项不作盲目扩展，剩余 TestFlight、Google News、YouTube Music 保留明确产品边界，待对专属功能接口补证。其余单规则按组别分批核实。

## 新增科研服务（7 项）

Semantic Scholar、Figshare、Zenodo、OSF：官方 API 及平台资料证明根域涵盖网页、API、数据与开发帮助，未扩大至共享云。bioRxiv、medRxiv：分别为公开预印本平台，仅纳入 research（不代表临床证据级别）；官方关于与投稿文档证明各自范围。DICOM 标准：官方标准站及 NEMA 的专用 dicom.nema.org 精确主机，拒绝 NEMA 通用域和邻近主机，同步 research 与 medical-imaging。来源及正反例已登记。

## 交通物流、银行、运营商、智能硬件与医疗（18 项新增）

仅纳入已核实专属网站后缀；官方应用、账户、开发或支持文档为证据，覆盖同域的业务接口而非声称已抓取所有终端流量。银行不引入停用旧根域、共享支付/身份/CDN；上海银行现行域依据本行公开报告与变更公告。IVPN 只含公共品牌域，不导入真实节点或 IP。Roborock 仅核定支持域，不将未知设备云端点推定为专属。证据链接见 overrides/evidence.json。

| ID | 名称 | 聚合组 | 后缀 | 正例 |
|---|---|---|---|---|
| grubhub | Grubhub | shopping | grubhub.com | developer.grubhub.com |
| fedex | FedEx / 联邦快递 | logistics | fedex.com | apis.fedex.com |
| delta | DeltaAirLines / 达美航空 | travel,airlines | delta.com | news.delta.com |
| kayak | KAYAK | travel | kayak.com | developers.kayak.com |
| chinaeastern | 东方航空 / ChinaEastern | travel,airlines | ceair.com | app.ceair.com |
| chinasouthern | 南方航空 / ChinaSouthern | travel,airlines | csair.com | mobile.csair.com |
| bankcomm | 交通银行 / BankOfCommunications | payments,banks-cn | bankcomm.com | creditcard.bankcomm.com |
| psbc | 邮储银行 / 中国邮政储蓄银行 | payments,banks-cn | psbc.com | phone.psbc.com |
| hxb | 华夏银行 / HuaxiaBank | payments,banks-cn | hxb.com.cn | sbank.hxb.com.cn |
| cgb | 广发银行 / ChinaGuangfaBank | payments,banks-cn | cgbchina.com.cn | wap.cgbchina.com.cn |
| shbank | 上海银行 / BankOfShanghai | payments,banks-cn | bosc.cn | www.bosc.cn |
| cricketwireless | CricketWireless / myCricket | telecom | cricketwireless.com | www.cricketwireless.com |
| optus | Optus / MyOptus | telecom | optus.com.au | www.optus.com.au |
| starhub | StarHub | telecom | starhub.com | www.starhub.com |
| roborock | 石头科技 / Roborock | iot | roborock.com | support.roborock.com |
| epocrates | epocrates | medicine | epocrates.com | discover.epocrates.com |
| webmd | WebMD | medicine | webmd.com | customercare.webmd.com |
| ivpn | IVPN | network,vpn-services | ivpn.net | api.ivpn.net |


## 新一轮既有业务深度复核

- Canva：固定源中原有 canvastatus.com，经 https://www.canvastatus.com/ 核对为官方状态，补专属后缀。https://www.canva.com/help/allow-canva-through-firewall/ 明列 Canva AI、Code、Apps 与分享域；其中公开分享与用户发布内容、第三方应用端点不机械收录；canva.ai 等非锁定项目单独待核，保留 Cloudflare 验证共享主机原归属。
- DrugBank：官方 API 文档、开发账户明确 api.drugbank.com、docs.drugbank.com、dev.drugbank.com，仅补三个精确入口，原 go.drugbank.com 保留；不把其他未知租户或区域全覆盖。
- Cleveland Clinic：官方 MyChart 的登录入口 mychart.clevelandclinic.org 及公开官方帮助页面实际引用 assets.clevelandclinic.org，补两个精确主机；不转移 Epic 共用登录及 Zoom 通用视频服务，原 my.clevelandclinic.org 保留。
- Mistral、Groq、Ollama：官方接口说明分别核实 https://docs.mistral.ai/studio/agents/reference/cli 、 https://console.groq.com/docs/openai 、 https://docs.ollama.com/quickstart 中的默认/区域 API 路径与登录，均已落在现有后缀内。不为增加数量拆出已涵盖子域或私有端点。
- Figma：官方 https://help.figma.com/hc/en-us/articles/19424714305943-Adjust-your-network-settings 明列额外网站发布、第三方 WAF、JS 和共享基础设施；不自动加入公共用户项目/共享主机，政府版和专属端点待单独确认。
- Replit：官方 https://docs.replit.com/features/project-setup/configuration 明确 replit.dev 是用户项目环境，replit.app 是用户部署范围，不能将全部用户站点当作 Replit 主服务，保留 replit.com。
- Midjourney： https://docs.midjourney.com/hc/en-us/articles/33329460426765-Website-Overview 确认现行生成、历史与编辑主站，Discord 通用平台不转移。

## AI 检索、推理、开发和创作服务（22 项新增）

第一方平台/API 文档核实服务范围和当前入口。Together AI 当前 .ai 主域及文档记载的旧精确 API；Vercel 官方迁移公告确认 v0.app 与 v0.dev 同一服务；fal.run/queue.fal.run、ydc-index.io 仅精确 API。Baseten 精确限定公共控制面与推理入口，未知用户部署子域不泛化；Bolt、Lovable、Modal 的用户托管域 bolt.host、lovable.app、modal.run、modal.direct 不纳入。Pika 仅创作平台 pika.art，不将另一个 AI Self 产品或第三方 CDN 混入。

| ID | 名称 | 聚合组 | 匹配 |
|---|---|---|---|
| firecrawl | Firecrawl | ai-tools,devtools | firecrawl.dev |
| tavily | Tavily | ai-tools,search | tavily.com |
| exa | Exa | ai-tools,search | exa.ai |
| browserbase | Browserbase | ai-tools,devtools | browserbase.com |
| togetherai | TogetherAI | ai-tools | together.ai =api.together.xyz |
| fireworksai | FireworksAI | ai-tools | fireworks.ai |
| baseten | Baseten | ai-tools,cloud-host | =baseten.co =www.baseten.co =docs.baseten.co =api.baseten.co =inference.baseten.co =app.baseten.co |
| replicate | Replicate | ai-tools | replicate.com |
| falai | fal / falAI | ai-tools | fal.ai =fal.run =queue.fal.run |
| modal | Modal | cloud-host,devtools | modal.com |
| heygen | HeyGen | ai-tools,creative | heygen.com |
| synthesia | Synthesia | ai-tools,creative | synthesia.io |
| lovable | Lovable | ai-tools,devtools | lovable.dev |
| bolt | Bolt.new | ai-tools,devtools | bolt.new |
| v0 | Vercel-v0 | ai-tools,devtools | v0.app v0.dev |
| ideogram | Ideogram | ai-tools,creative | ideogram.ai |
| leonardo | LeonardoAI | ai-tools,creative | leonardo.ai |
| krea | Krea | ai-tools,creative | krea.ai |
| pika | Pika | ai-tools,creative | pika.art |
| lumaai | LumaAI | ai-tools,creative | lumalabs.ai |
| gamma | Gamma | ai-tools,office-tools | gamma.app |
| youcom | You.com | ai-tools,search | you.com =ydc-index.io |

## 办公生产力、协作、表单和搜索（24 项新增）

官方 API、客户端、网络和账户文档作为证据；同产品不同版本与入口合并至永久ID，不拆成多个假单项。Lucid 官方网络列表核实共用的同厂套件域及专属 CDN，仅精准纳入 Lucid 的 readme.io 实例；不引入整个 readme.io 或 AWS 域。Loom 官方网络要求明确其专属媒体 S3 bucket，唯一新交叉为该精确主机与既有 AWS 后缀，Loom 在 AWS 之前；其他 S3 主机仍属 AWS，Atlassian 通用对象存储、IP 查询/分析、Intercom 等共享域未纳入，且不改变原有双方其他匹配。Basecamp 的 Launchpad 为同厂多产品认证入口，不转移。Typeform 欧区仅精确官方 API；Smartsheet Gov 精确 API。

| ID | 名称 | 聚合组 | 匹配 |
|---|---|---|---|
| basecamp | Basecamp | office-tools | basecamp.com =3.basecampapi.com |
| teamwork | Teamwork.com | office-tools | teamwork.com |
| smartsheet | Smartsheet | office-tools | smartsheet.com =api.smartsheetgov.com |
| wrike | Wrike | office-tools | wrike.com |
| xmind | XMind / 思维导图 | office-tools | xmind.app |
| mindmeister | MindMeister | office-tools | mindmeister.com |
| drawio | draw.io / diagrams.net | office-tools,creative | drawio.com draw.io diagrams.net |
| lucid | Lucid / Lucidchart / Lucidspark / Lucidscale | office-tools,creative | lucidchart.com lucid.app lucidcdn.net lucid.co lucidextensions.app lucidscale.com lucidspark.com lucidforeducation.com =lucid.readme.io |
| whimsical | Whimsical | office-tools,creative | whimsical.com |
| descript | Descript | office-tools,creative | descript.com |
| loom | Loom | office-tools | loom.com =loom-media-production.s3-accelerate.amazonaws.com |
| calendly | Calendly | office-tools | calendly.com |
| doodle | Doodle | office-tools | doodle.com |
| typeform | Typeform | office-tools | typeform.com =api.typeform.eu |
| jotform | Jotform | office-tools | jotform.com |
| tally | Tally | office-tools | tally.so |
| capacities | Capacities | office-tools | capacities.io |
| logseq | Logseq | office-tools | logseq.com |
| anytype | Anytype | office-tools | anytype.io |
| excalidraw | Excalidraw | office-tools,creative | excalidraw.com |
| tldraw | tldraw | office-tools,creative | tldraw.com |
| kagi | Kagi | search | kagi.com |
| brave | Brave / BraveSearch | search,network | brave.com |
| ecosia | Ecosia | search | ecosia.org |

## 银行保险、医学影像与研究工具（29 项新增）

新增8家银行（包括徽商银行）、4个保险服务、7项医学影像与医学研究服务、3个开放学术索引及7项国内医疗与科研工具。正式官方产品、学会、期刊和 API 文档作为证据。中国人寿官方核实其同品牌寿险、财险、养老各站点，未将已独立的广发银行域归入保险规则。Europe PMC 的公开 API 路径位于共享 www.ebi.ac.uk 下，域规则无法限制 URL 路径，不扩大整个 EBI 主机；不把学会外部共用 Wiley/Springer 期刊平台重分配。全部属于新独立ID而非已有组重名或重复服务。

| ID | 名称 | 聚合组 | 匹配 |
|---|---|---|---|
| bankofningbo | 宁波银行 / BankOfNingbo | payments,banks-cn | nbcb.com.cn |
| bankofjiangsu | 江苏银行 / BankOfJiangsu | payments,banks-cn | jsbchina.cn |
| bankofnanjing | 南京银行 / BankOfNanjing | payments,banks-cn | njcb.com.cn |
| bankofhangzhou | 杭州银行 / BankOfHangzhou | payments,banks-cn | hzbank.com.cn |
| bankofchengdu | 成都银行 / BankOfChengdu | payments,banks-cn | bocd.com.cn |
| bankofchongqing | 重庆银行 / BankOfChongqing | payments,banks-cn | cqcbank.com |
| huishangbank | 徽商银行 / HuishangBank | payments,banks-cn | hsbank.com.cn |
| czbank | 浙商银行 / ChinaZheshangBank | payments,banks-cn | czbank.com |
| cpic | 中国太保 / 太平洋保险 / CPIC | payments | cpic.com.cn |
| picc | 中国人保 / PICC | payments | picc.com |
| chinalife | 中国人寿 / ChinaLife | payments | chinalife.com.cn e-chinalife.com chinalife-p.com.cn clpc.com.cn |
| geico | GEICO | payments | geico.com |
| europepmc | EuropePMC | research,medicine | europepmc.org |
| esr | 欧洲放射学会 / ESR | medical-imaging,medicine | myesr.org |
| ismrm | ISMRM / 国际磁共振医学学会 | medical-imaging,medicine | ismrm.org |
| snmmi | SNMMI / 核医学与分子影像学会 | medical-imaging,medicine | snmmi.org |
| siim | SIIM / 医学影像信息学会 | medical-imaging,medicine | siim.org |
| aapm | AAPM / 美国医学物理学家协会 | medical-imaging,medicine | aapm.org |
| radiologyassistant | RadiologyAssistant / 放射学助手 | medical-imaging,medicine | radiologyassistant.nl |
| doaj | DOAJ / 开放获取期刊目录 | research | doaj.org |
| unpaywall | Unpaywall | research | unpaywall.org |
| lens | TheLens / Lens | research | lens.org |
| haodf | 好大夫在线 | medicine | haodf.com |
| chunyuyisheng | 春雨医生 | medicine | chunyuyisheng.com |
| guahao | 微医 / 挂号网 | medicine | guahao.com |
| medlive | 医脉通 | medicine,research | medlive.cn |
| yiigle | 中华医学期刊 / 中华医学期刊全文数据库 / MedNexus | medicine,research | yiigle.com |
| overleaf | Overleaf | research,office-tools | overleaf.com |
| paperpile | Paperpile | research,office-tools | paperpile.com |

## 既有主流服务再复核（不计新增ID）

| ID | 新增匹配 | 第一方范围依据 |
|---|---|---|
| mojang | minecraft.net、minecraft-services.net | https://edusupport.minecraft.net/hc/en-us/articles/4404784181524-URLs-Used-by-Minecraft-Education 官方列明 Minecraft 客户端及多人服务；独立共享 Xbox、PlayFab、Azure 不引入。 |
| iflytek | xfyun.cn | https://edu.iflytek.com/about-us/news/company-news/83.html 与 https://www.xfyun.cn/ 明确星火/讯飞开放平台和静态资源。 |
| flatpak | flathub.org | https://docs.flatpak.org/en/latest/using-flatpak.html 官方默认仓库安装、更新实例；不添加其他可自建仓库。 |
| theguardian | 精确 content.guardianapis.com | https://open-platform.theguardian.com/documentation/ 官方工程 API，仅补精确已证实入口，原始锁仍保留。 |
| ximalaya | xmcdn.com | https://security.ximalaya.com/announcement/msg/54 声明该域为喜马拉雅 SRC 自有范围，与锁定来源吻合。 |
| clarivate | webofscience.com | https://clarivate.com/academia-government/scientific-and-academic-research/research-discovery-and-referencing/web-of-science/wos-researcher-profiles/ 明确当前核心 Web of Science 注册入口，账号/检索接口随该后缀。 |

F1 TV 的官方旧域公告存在但目前未能读回 f1tv.com，且现行 f1help.formula1.com 已匹配；不据旧文添加。Python 旧 pythonhosted.org 文档托管已变更，当前包托管另有独立平台，不盲目将其并入 Python 工具。TED、edX 的媒体可能来自其他平台，仍待专属 CDN 的现时证据，Bandcamp 的第三方用户内容/现用静态主机需进一步确认，仅保留已有规则。

## 游戏、物流和运营商现有覆盖（再补 6 项）

| ID | 新增匹配 | 第一方证据 |
|---|---|---|
| 2kgames | 2k.com | https://support.2k.com/hc/en-us/articles/115015202748-2K-Account-FAQ 官方账号入口和服务支持。 |
| sf-express | sf-international.com | https://ccsp-egmas-static.sf-express.com/sfoss/download/html/SF_PRIVACY_POLICY_20230323.html 官方隐私政策直接引用顺丰国际业务域，原顺丰主域保留。 |
| upai | upyun.com | https://www.upyun.com/terms 现行官网和服务定义；租户资源域 upaiyun.com 明确为用户资源，不能按单一应用范围扩大。 |
| hkt | hkcsl.com、1010.com.hk、netvigator.com | https://www.hkt.com/consumer/mitsuishoppingprivilege/coupon_en.html 与 https://login.netvigator.com/eng/login.html 官方运营商条款、登录；独立服务仍以既有 HKT 永久 ID 管理。 |
| chinatower | chinatowercom.cn | https://ebid.chinatowercom.cn/zgtt/gggs/003001/20261023/4fb69be1-920a-49e2-bc73-7bb3a337366e.html 官方电子采购入口及注册手册。 |
| hainanairlines | hnair.com | https://www.hnair.com/xsy/hnhkapp/ 及 https://www.hnair.com/ 官网购票、值机、App 下载。 |

OpenWrt 与 LEDE 的合并已有旧年官方公告，但当前未验证旧域仍服务，不额外加入；快递100官方主站与 API 已在当前 kuaidi100.com 后缀下，其他别名待官方证据。

## 411 个基线单规则全量分诊

以正式发布的 provenance 中的 411 项为基准，对每项核对原匹配是否仍保留、当前数量、锁定源显式条目是否已在本服务或其他服务覆盖，以及剩余候选。逐项表 [DEPTH-V31-TRIAGE.tsv](DEPTH-V31-TRIAGE.tsv)（候选例仅供继续核验，不具备发布资格）。结果：
- `expanded-first-party`: 22
- `locked-no-uncovered-explicit-candidate`: 86
- `locked-outside-candidates-need-evidence`: 125
- `manual-source-needs-depth-followup`: 148
- `protected-exact-boundary`: 14
- `retained-first-party-checked`: 16

这是逐项静态来源分诊，不是 411 个客户端的真机流量验收或每个潜在业务端点的官方验证。锁定来源无未覆盖显式候选不等于完整，更不等于无需维护；原为精确主机的专项及产品边界不扩大。后续按实际业务、共享基础设施及第一方证据持续补强。

## 发布前全面复审

详见 [3.1 发布前优化验收](OPTIMIZATION-V31.md)。上述逐项分诊表已同步最终复审中新增匹配的五个基线单规则服务。
