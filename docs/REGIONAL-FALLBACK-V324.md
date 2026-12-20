# 大陆与海外兜底规则

当前每个地区只保留一套可单独订阅的域名规则。订阅 ID 与路径不变：

- 大陆兜底规则：`mainland-regional`
- 海外兜底规则：`overseas-regional`

它们不要求先订阅项目里的其他集合。与专项一起使用时，先排列明确业务规则，再放地区兜底，最后是客户端的最终策略。跨集合重复不会被视为缺陷。规则不自动指定直连或代理，不提供全网、全部 IP 或流量地理定位保证。

## 来源和筛选

基础分类来自锁定的 [V2Fly 构建](https://github.com/v2fly/domain-list-community/releases/tag/20261219053929)。大陆补充使用锁定的 [dnsmasq-china-list 通用表](https://github.com/felixonmars/dnsmasq-china-list/blob/96305152fb56383b94faff21fe5c38002d0864d6/accelerated-domains.china.conf)，只表明上游记录了境内 DNS 或服务接入证据，并不等于当前用户直接访问一定正常。Apple、Google 等专项表不混入。排除公共后缀、共享平台和明确跨区冲突，不扩大仅能证明精确主机的范围。海外不以大陆名单的补集推导。来源版本、许可、筛选和摘要可独立复核。

旧两份补充版在相应正式发布获批后从 Stable 退役，历史 Fixed 继续按原产物使用。新配套订阅使用同客户端、同格式的地区兜底规则。不得直接推断任何私人配置已经迁移；iPhone 实际导入与业务命中需实测。
