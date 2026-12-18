# 选择组合

[在线检索](https://cgc-rules.pristinegenet1.chatgpt.site) · [目录](CATALOG.md) · [复制全部地址](catalog.csv)

先在配置副本试用。每个服务只选一种形式。Surge 的 domain、non-ip 均只含域名，Telegram、LAN、social 有独立 IP 文件。组合版已包含两部分。Stash 与 mihomo 选 classical 可直接获取全集。domain 与 ipcidr 适合分离 DNS 触发时机。Shadowrocket 先在测试配置验证。

## 精简组合

下例仅展示规则段，需已有 Proxy 策略。按本地需要调整。保留既有 FINAL、防泄漏与 DNS 设置。示例没有设置预匹配。

```ini
[Rule]
RULE-SET,https://raw.githubusercontent.com/CGC0526/CGC-Rules/stable/Surge/combined/lan.list,DIRECT,no-resolve
DOMAIN-SET,https://raw.githubusercontent.com/CGC0526/CGC-Rules/stable/Surge/domain/translate.list,DIRECT
DOMAIN-SET,https://raw.githubusercontent.com/CGC0526/CGC-Rules/stable/Surge/domain/academic.list,DIRECT
DOMAIN-SET,https://raw.githubusercontent.com/CGC0526/CGC-Rules/stable/Surge/domain/emby.list,DIRECT
DOMAIN-SET,https://raw.githubusercontent.com/CGC0526/CGC-Rules/stable/Surge/domain/ai.list,Proxy
DOMAIN-SET,https://raw.githubusercontent.com/CGC0526/CGC-Rules/stable/Surge/domain/youtube.list,Proxy
```

## 完整组合

按 [order.json](../profiles/order.json) 从上向下选择需要的服务。同策略才用组合替代成员。风险项独立开关，默认不添加。选 basic 或 enhanced 时跳过它们包含的单项。对支付、推送与登录使用现有策略，避免第三方认证被硬分到某一家服务。mainland 与 global 只有精选应用，地域判定及兜底保留原配置。Emby 自建服务器需要单独填写主机，公开集仅覆盖官方服务。API、CDN 与用户托管站点可能共享域名，shared-google 放在细分服务之后。

Loon 在 Remote Rule 段添加一行，策略名需存在。

```ini
[Remote Rule]
https://raw.githubusercontent.com/CGC0526/CGC-Rules/stable/Loon/combined/telegram.list,Proxy
```

Stash 示例。mihomo 将路径中的 Stash 改为 mihomo。IPv6 或纯 IP 分离时另建 ipcidr 提供者，在按需解析阶段调用。

```yaml
rule-providers:
  cgc-ai:
    type: http
    behavior: domain
    path: ./rules/cgc-ai.yaml
    url: https://raw.githubusercontent.com/CGC0526/CGC-Rules/stable/Stash/domain/ai.yaml
    interval: 43200
rules:
  - RULE-SET,cgc-ai,Proxy
```

Shadowrocket 测试片段

```ini
RULE-SET,https://raw.githubusercontent.com/CGC0526/CGC-Rules/stable/Shadowrocket/combined/ai.list,PROXY
```

## 故障检查

比较清单中的大小和 SHA-256。确认返回原始内容而非 GitHub HTML。确保规则域名能从已有网络启动下载，避免依赖尚未加载的策略。出现不一致时整套切换至同一 Fixed。请勿将配置、节点、日志原文或凭据贴进 Issues。
