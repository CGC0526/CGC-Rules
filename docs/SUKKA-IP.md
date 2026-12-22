# Sukka IP 原生专项（候选）

永久 ID：`sukka-reject-ip`。全量上游 [原始规则](https://ruleset.skk.moe/List/ip/reject.conf)（AGPL-3.0，保留来源头部、原始许可和源码出处）。[锁定输入](../sources/native/lock.json) 与原作者 [构建源码](https://github.com/SukkaW/Surge) 随版本追踪；公开分发已经确认。CGC 自有编译工具沿用 MIT，独立第三方包不改标 MIT。

- 780 条（763 IPv4、2 IPv6、15 ASN；42 条 no-resolve；3 条非全球可路由网段）。Surge 原始订阅逐字节一致；不剥除选项、ASN，不对网络范围进行合并或扩大。
- Loon、Shadowrocket 采用原生列表，Stash、mihomo 采用 classical YAML。**只有兼容的原生格式，不提供会丢失 ASN 或解析选项的 ipcidr/domain 格式**。Shadowrocket 的全部原生匹配需真机确认，其他 iOS 客户端也未作实载保证。
- 这是混合 IP 拒绝专项，不代表每条均为恶意 IP；可能涉及正常共享设施、内网、DNS 污染防护和整个 ASN。默认不启用、不与既有组重复合并、不改变本仓库原有优先级。保持用户原有策略和匹配位置，特别是 DNS 解析顺序。
- 规则检索与 AI 目录显示单独的完整原始文件（matchesPath）；清单单列与核心已有 IP 网段的相交计数。浏览器没有实时 ASN 数据库及 DNS 上下文，不提供误导性的完整匹配结论。应用实测才是最终依据。
- 使用原始公开链接每天检查源数据、许可、更新日期。初始上游归档镜像固定参考仅用于复现，不当作活跃来源。超过72小时未更新或最新数据不可用时记录待复核；来源未换锁的发布依照 [来源门禁](SOURCE-GATE.md) 保留上一已验收快照。新数据采用仍需严格验证时效，许可或固定证据异常阻断发布。
  `python build/native_watch.py --stage` 生成独立更新及增删资料；按现有审批、语义、完整回归、Stable/Fixed 回读流程维护。
