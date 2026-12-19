# 3.2.4 同名规则复核：第一批服务覆盖

把原配置中的 118 个服务或类别与另一仓库的公开 Loon 快照逐一比对。该快照是候选线索，不作为本批产物的数据来源，不转载其内容或许可。用于纳入的 17 个服务端点均独立从本库现有、已锁版且带 MIT 许可的 [V2Fly 原始数据](../sources/lock.json) 选取；原服务 ID、规则路径及相对优先级保持不变。

| 补足对象 | 变更用途 |
|---|---|
| BBC、Discord、LINE | 图像与媒体交付、状态页、官方短链接和应用内容 |
| Netflix、Pinterest、Reddit | 专用测速、图片及媒体内容 |
| Spotify、Telegram、TikTok | 设备生态和链接、评论或开发服务、历史短视频资源 |

参考：[同名规则公开目录](https://github.com/blackmatrix7/ios_rule_script/tree/0b6897dc17e0c513d25449c935a9694818e32f0c/rule/Loon)；[Discord 状态页归属](https://support.discord.com/hc/en-us/articles/115001310031-Voice-Connection-Errors)；[TikTok 与 musical.ly](https://newsroom.tiktok.com/musical-ly-and?lang=en)。

没有合入附带第三方资产的综合名单、按名称猜归属的域名、既有其它服务的匹配范围或共享 CDN 父域。国内和海外的宽表是另一个审查项：公开来源把普通规则与域名集拆为两份，文件头统计不能作为装载证明。宽表须分别核对来源许可、地理归类与交叉边界；不要照搬进当前精审聚合，不承诺与旧客户端的 15.7 万条逐项等价。旧 Stable 别名退役不在此次变更范围。
