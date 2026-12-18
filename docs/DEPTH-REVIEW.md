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
