# CGC Rules

[3.0 架构与验收记录](docs/V3.md) · 下方订阅信息对应已发布基线。

> **主要为个人自用**。按应用和服务整理网络分流规则，首要适配 Surge iOS。

[在线检索与复制](https://cgc-rules.pristinegenet1.chatgpt.site)　/　[使用与组合](docs/USAGE.md)　/　[AI 调用指南](docs/AI.md)　/　[服务目录](docs/CATALOG.md)　/　[全部链接 CSV](https://raw.githubusercontent.com/CGC0526/CGC-Rules/main/docs/catalog.csv)

**正式 3.1.0**　·　1,300 个单项　·　63 个组合　·　3,678 条规则　·　5 类客户端

[3.1.0 发布记录](https://github.com/CGC0526/CGC-Rules/releases/tag/v3.1.0) · [发布复审](docs/OPTIMIZATION-V31.md) · [AI 机器目录](https://raw.githubusercontent.com/CGC0526/CGC-Rules/stable/ai/catalog.json)

| 客户端 | 建议入口 |
|---|---|
| Surge | [纯域名](https://github.com/CGC0526/CGC-Rules/tree/stable/Surge/domain) · [非 IP](https://github.com/CGC0526/CGC-Rules/tree/stable/Surge/non-ip) · [IP](https://github.com/CGC0526/CGC-Rules/tree/stable/Surge/ip) · [组合](https://github.com/CGC0526/CGC-Rules/tree/stable/Surge/combined) |
| Loon | [单项合并](https://github.com/CGC0526/CGC-Rules/tree/stable/Loon/combined) |
| Stash | [YAML](https://github.com/CGC0526/CGC-Rules/tree/stable/Stash) |
| Shadowrocket | [兼容列表，待实机复核](https://github.com/CGC0526/CGC-Rules/tree/stable/Shadowrocket/combined) |
| mihomo | [YAML](https://github.com/CGC0526/CGC-Rules/tree/stable/mihomo) |

检索页支持中英文别名和域名反查。可先试 [Apple 生态](https://raw.githubusercontent.com/CGC0526/CGC-Rules/stable/Surge/combined/apple-family.list)、[AI 工具](https://raw.githubusercontent.com/CGC0526/CGC-Rules/stable/Surge/combined/ai-tools.list) 或 [医学影像](https://raw.githubusercontent.com/CGC0526/CGC-Rules/stable/Surge/combined/medical-imaging.list) 的 Surge 组合地址。

Stable 跟随最新验收批次，Fixed 固定至提交。先放细分规则，再放平台通用规则。广告和追踪按需添加。地域组只涵盖部分服务。请注意 [单规则项目的覆盖边界](docs/DEPTH.md)。

[Stable 清单](https://raw.githubusercontent.com/CGC0526/CGC-Rules/stable/manifest.json) · [3.1.0 固定清单](https://raw.githubusercontent.com/CGC0526/CGC-Rules/02af85297473b76d6b8689a28626abb02fec728b/manifest.json) · [3.0.0 固定清单](https://raw.githubusercontent.com/CGC0526/CGC-Rules/122060b62031ee6ba3d40b7be221f54ece21aaea/manifest.json) · [验收](docs/AUDIT.md) · [版本边界](docs/COMPATIBILITY.md)

[架构](ARCHITECTURE.md) · [设计标准](DESIGN-STANDARD.md) · [维护](MAINTENANCE.md) · [发布与回退](RELEASE.md) · [交接](HANDOFF.md)

## 来源与使用范围

感谢 [v2fly](https://github.com/v2fly/domain-list-community)、[Telegram](https://core.telegram.org/resources/cidr.txt) 和 [相关项目](docs/SOURCES.md)。自有代码采用 [MIT](LICENSE)，第三方数据保留各自来源与许可。规则无法覆盖所有业务、地区和版本，使用前请在配置副本验证关键功能。反馈请提交 [Issue](https://github.com/CGC0526/CGC-Rules/issues)，注明版本、客户端和脱敏复现条件。
