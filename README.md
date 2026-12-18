# CGC Rules

> **主要为个人自用**。按应用和服务整理网络分流规则，首要适配 Surge iOS。

[在线检索与复制](https://cgc-rules.pristinegenet1.chatgpt.site)　/　[使用与组合](docs/USAGE.md)　/　[服务目录](docs/CATALOG.md)　/　[全部链接 CSV](docs/catalog.csv)

**1.0.0**　·　65 个单项　·　16 个组合　·　5 类客户端

| 客户端 | 建议入口 |
|---|---|
| Surge | [纯域名](https://github.com/CGC0526/CGC-Rules/tree/stable/Surge/domain) · [非 IP](https://github.com/CGC0526/CGC-Rules/tree/stable/Surge/non-ip) · [IP](https://github.com/CGC0526/CGC-Rules/tree/stable/Surge/ip) · [组合](https://github.com/CGC0526/CGC-Rules/tree/stable/Surge/combined) |
| Loon | [单项合并](https://github.com/CGC0526/CGC-Rules/tree/stable/Loon/combined) |
| Stash | [YAML](https://github.com/CGC0526/CGC-Rules/tree/stable/Stash) |
| Shadowrocket | [兼容列表，待实机复核](https://github.com/CGC0526/CGC-Rules/tree/stable/Shadowrocket/combined) |
| mihomo | [YAML](https://github.com/CGC0526/CGC-Rules/tree/stable/mihomo) |

优先使用检索页复制原始文件地址。Stable 跟随最新验收批次，Fixed 固定至提交。先放细分规则，再放平台通用规则。广告和追踪按需添加。地域组只涵盖部分服务。

[Stable 清单](https://raw.githubusercontent.com/CGC0526/CGC-Rules/stable/manifest.json) · [1.0.0 固定清单](https://raw.githubusercontent.com/CGC0526/CGC-Rules/e2d7c0ff05f378b4ba15060b03072479fab1cfb6/manifest.json) · [验收](docs/AUDIT.md) · [版本边界](docs/COMPATIBILITY.md)

[架构](ARCHITECTURE.md) · [设计标准](DESIGN-STANDARD.md) · [维护](MAINTENANCE.md) · [发布与回退](RELEASE.md) · [交接](HANDOFF.md)

## 来源与使用范围

感谢 [v2fly](https://github.com/v2fly/domain-list-community)、[Telegram](https://core.telegram.org/resources/cidr.txt) 和 [相关项目](docs/SOURCES.md)。自有代码采用 [MIT](LICENSE)，第三方数据保留各自来源与许可。规则无法覆盖所有业务、地区和版本，使用前请在配置副本验证关键功能。反馈请提交 [Issue](https://github.com/CGC0526/CGC-Rules/issues)，注明版本、客户端和脱敏复现条件。
