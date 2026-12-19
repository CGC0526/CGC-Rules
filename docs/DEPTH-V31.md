# 3.0 基线后的覆盖复核（候选，持续更新）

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
