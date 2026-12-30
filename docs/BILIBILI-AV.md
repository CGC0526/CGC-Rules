# Bilibili 独立影音覆盖补强（候选）

基线：v5.0.1 正式产物 `4d12323074d631c6e6a0d1bd89ca498d33b3d8b7`；源码 `4a150ed10de32d5454c5f8ba7fbc7d7ece882d5c`。2026-12-30 CGC 批准候选补强与验收，未批准发布。

- Bilibili 原 2 个后缀保留；补入 10 个主站/播放接口/短链/国际站后缀，以及现有 `bilibili-cdn` 全部 9 个后缀，共 21 条。旧 CDN 独立规则不删减。仅选已锁定的 V2Fly `data/bilibili` 与已审 CDN 条目，不递归纳入 `include:bilibili-game`、漫画、猫耳、支付或共享 Akamai 父域。未选历史别名和未审 CDN 条目不宣称已废弃。
- 来源锁 `091604b5a3d20aa5793bbb8fc92033f9c9f59208` 不变，MIT 许可及快照原始文件保留。`sources/data/bilibili` SHA-256 `dbe560654836a368cf5c36ed3962f5fe983f07d0f160aa8ca7e48f63cbec527b`；`sources/data/bilibili-cdn` SHA-256 `13f3606396902e6b405afb3c8741ef3a1b574845f366a9181645acb57e60565d`。`@bilibili-av-reviewed` 记录两个锁定来源及官方依据：B站网络诊断、直播播放器文档、国际站介绍、BILISRC协议。官方页面分别证明相关服务角色，而非逐条证明所有域名当前实际可用；其余域名的证据为锁定快照及既有审核结果。
- 11 个新增有意交叉：9 个 CDN 同后缀，PCDN `pcdn.biliapi.net` 与 HTTPDNS `httpdns.bilivideo.com` 仍由既有更高优先级专项处理。`live-comet.mcdn.bilivideo.cn` 参考组合从 `bilibili-cdn` 命中改为 `bilibili`，是本次明确影音完整性目标，CDN 单独订阅不受影响。测试涵盖五端及游戏/支付/漫画/无关域名反例。
- 所有正式订阅路径、规则 ID、历史退役、其他独立服务保持；包含 Bilibili 的组合自然继承扩展范围。实际配置须保持安全专项在 Bilibili 前、Bilibili 在 Local Media / 地区兜底前；不修改用户配置。真机港澳台播放及实际路由仍由 Cherry / VPN 专家确认，不能从 Linux 内核测试推定播放成功。
