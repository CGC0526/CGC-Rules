<div align="center">

<img src="docs/brand-mark.svg" alt="CGC Rules" width="72" height="72">

# CGC Rules

**独立网络分流规则集**

主要为个人自用 · 以 Surge iOS 为首要适配目标

[**在线检索与复制**](https://cgc-rules.pristinegenet1.chatgpt.site)　·　[**AI 调用指南**](docs/AI.md)　·　[**使用指南**](docs/USAGE.md)

**[v3.1.0](https://github.com/CGC0526/CGC-Rules/releases/tag/v3.1.0)** · 正式发布  
1,300 个单项 · 63 个聚合 · 3,678 条规则  
12,287 份订阅 · 5 类客户端

</div>

## 规则订阅

按应用、别名或域名检索，选择客户端与格式后复制对应链接。

| 客户端 | 订阅目录 |
| :-- | :-- |
| **Surge** | [组合](https://github.com/CGC0526/CGC-Rules/tree/stable/Surge/combined) · [域名](https://github.com/CGC0526/CGC-Rules/tree/stable/Surge/domain) · [非 IP](https://github.com/CGC0526/CGC-Rules/tree/stable/Surge/non-ip) · [IP](https://github.com/CGC0526/CGC-Rules/tree/stable/Surge/ip) |
| **Loon** | [组合列表](https://github.com/CGC0526/CGC-Rules/tree/stable/Loon/combined) |
| **Stash** | [YAML](https://github.com/CGC0526/CGC-Rules/tree/stable/Stash) |
| **Shadowrocket** | [兼容列表](https://github.com/CGC0526/CGC-Rules/tree/stable/Shadowrocket/combined) |
| **mihomo** | [YAML](https://github.com/CGC0526/CGC-Rules/tree/stable/mihomo) |

[完整服务目录](docs/CATALOG.md)　·　[全部链接 CSV](https://raw.githubusercontent.com/CGC0526/CGC-Rules/main/docs/catalog.csv)　·　[AI 机器目录](https://raw.githubusercontent.com/CGC0526/CGC-Rules/stable/ai/catalog.json)

### 常用组合 · Surge

[Apple 生态](https://raw.githubusercontent.com/CGC0526/CGC-Rules/stable/Surge/combined/apple-family.list)　·　[AI 工具](https://raw.githubusercontent.com/CGC0526/CGC-Rules/stable/Surge/combined/ai-tools.list)　·　[医学影像](https://raw.githubusercontent.com/CGC0526/CGC-Rules/stable/Surge/combined/medical-imaging.list)

## 版本与使用

- **Stable** — 跟随验收后的正式发布，日常订阅推荐使用。
- **Fixed** — 固定于指定产物提交，适合复现与回退。

[Stable 清单](https://raw.githubusercontent.com/CGC0526/CGC-Rules/stable/manifest.json)　·　[3.1.0 Fixed](https://raw.githubusercontent.com/CGC0526/CGC-Rules/02af85297473b76d6b8689a28626abb02fec728b/manifest.json)　·　[3.0.0 Fixed](https://raw.githubusercontent.com/CGC0526/CGC-Rules/122060b62031ee6ba3d40b7be221f54ece21aaea/manifest.json)

细分规则优先于平台通用规则；聚合包与成员不必重复导入。广告、追踪规则按需使用，地域分组非全量覆盖。仅提供独立外部规则集，不包含私人配置。

<details>
<summary><strong>项目文档与质量标准</strong></summary>

| 文档 | 内容 |
| :-- | :-- |
| [架构](ARCHITECTURE.md) · [设计标准](DESIGN-STANDARD.md) | 数据模型与规则边界 |
| [维护](MAINTENANCE.md) · [发布与回退](RELEASE.md) · [交接](HANDOFF.md) | 自动检查、审核制度与版本管理 |
| [验收](docs/AUDIT.md) · [3.0 架构记录](docs/V3.md) · [3.1 复审](docs/OPTIMIZATION-V31.md) | 质量与发布证据 |
| [覆盖深度](docs/DEPTH.md) · [兼容性](docs/COMPATIBILITY.md) | 业务覆盖与设备测试边界 |

</details>

## 致谢与说明

感谢 [v2fly](https://github.com/v2fly/domain-list-community)、[Telegram](https://core.telegram.org/resources/cidr.txt) 及[相关项目](docs/SOURCES.md)。网站图标来源：[CGC Icons](https://github.com/CGC0526/CGC-Icons)。

自有代码采用 [MIT](LICENSE)，第三方数据保留各自来源与许可。规则不保证涵盖全部业务、地区和版本，Shadowrocket 等未实机验证的项目见兼容说明。使用前请在配置副本验证关键功能。

[问题反馈](https://github.com/CGC0526/CGC-Rules/issues)（请注明版本、客户端及脱敏复现条件）

<sub>CGC0526 · CGC Rules</sub>
