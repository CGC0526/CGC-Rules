# 选择组合

[在线检索](https://cgc-rules.pristinegenet1.chatgpt.site) · [目录](CATALOG.md) · [复制全部地址](catalog.csv)

先在配置副本试用。每个服务只选一种形式。Surge 的 domain、non-ip 均只含域名，Telegram、LAN、social、messaging 有独立 IP 文件。组合版已包含两部分。Stash 与 mihomo 选 classical 可直接获取全集。domain 与 ipcidr 适合分离 DNS 触发时机。Shadowrocket 先在测试配置验证。

## 精简组合

全站只提供中立外链，以下策略均为示例。下例仅展示规则段，需已有 Proxy 策略。按本地需要调整。保留既有 FINAL、防泄漏与 DNS 设置。示例没有设置预匹配。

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

## 新版常用入口

| 目标 | 精简选择 | 扩展选择 |
|---|---|---|
| Apple | apple、icloud、apns | apple-family |
| Google | google、translate、youtube | google-family |
| Microsoft | microsoft、onedrive、outlook | ms-family |
| 模型和编程 | ai | ai-tools |
| 科研与临床 | academic | medicine 或 research |
| 影音 | media-cn、media-global | cn-video、streaming、audio |
| 广告与追踪 | basic | ad-extended 和 privacy 按需选择 |

以上是按服务划分的组合，扩展选择的成员不一定是精简选择的超集。可在检索站展开成员。需要分别指定策略时，先放登录、翻译、推送、支付等细分集合。共享 CDN、云托管、设备厂商和运营商类别可能承载第三方流量，不要一键全部启用。pcdn 只含一个主机，无法拦截全部 P2P。security-tools 是安全厂商和证书服务，切勿当成恶意域名拦截包。

## 3.0 正式新增专项组合

这些组合已在 3.0.0 正式发布，提供 Stable/Fixed 订阅入口；不要引用开发分支。原有组合的历史成员和顺序不变。只在整组使用同一策略时选择组合，不与成员或更广集合重复引入。金融、运营商和 VPN 仅供分类，不代表建议固定代理/直连，也不含个人配置或私有连接参数。

| ID | 组名 | 单项数 |
|---|---|---|
| banks-cn | 国内银行 | 11 |
| banks-us | 美国银行与信用卡 | 9 |
| airlines | 航空公司 | 14 |
| medical-imaging | 医学影像与放射学 | 10 |
| vpn-services | 商业VPN服务 | 6 |
| network-overlay | 虚拟组网 | 3 |
