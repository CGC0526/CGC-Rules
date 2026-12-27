# CGC Rules

面向 **Surge、Loon、Stash、Shadowrocket 与 Mihomo** 的网络分流规则库。主要为自用，按下方许可公开分享。

**[打开 CGC 规则库](https://cgc-rules.pristinegenet1.chatgpt.site)**　·　[订阅与使用指南](docs/USAGE.md)　·　[完整目录](docs/CATALOG.md)

**正式版本**：[v5.0.0](https://github.com/CGC0526/CGC-Rules/releases/tag/v5.0.0)

<a name="规则工作台"></a>

## 快速开始

1. 在规则库搜索应用、别名或域名，再选客户端和规则格式。
2. 日常使用复制 **Stable**；要锁定版本或准备回退，复制 **Fixed**。
3. 先在配置副本里验证。专项规则放在地区兜底之前，聚合包和成员不必重复导入。

组合订阅可以预览匹配顺序；自动化工具可查阅 [AI 调用指南](docs/AI.md)，按永久服务 ID 选取链接。仓库只提供外部规则集，不生成或发布私人配置。

<details>
<summary>覆盖规模与完整目录</summary>

<!-- overview:start -->
## 规则库

| 规则库 | 数量 | 订阅与使用 |
| --- | ---: | --- |
| [普通服务单项](docs/CATALOG.md) | 1,520 | [在线检索](https://cgc-rules.pristinegenet1.chatgpt.site) · [AI 调用指南](docs/AI.md) |
| [聚合规则](docs/USAGE.md) | 83 | [Apple 生态](https://raw.githubusercontent.com/CGC0526/CGC-Rules/stable/Surge/combined/apple-family.list) · [AI 工具](https://raw.githubusercontent.com/CGC0526/CGC-Rules/stable/Surge/combined/ai-tools.list) · [医学影像](https://raw.githubusercontent.com/CGC0526/CGC-Rules/stable/Surge/combined/medical-imaging.list) |
| 五端订阅文件（不含别名） | 14,831 | [全部链接 CSV](https://raw.githubusercontent.com/CGC0526/CGC-Rules/main/docs/catalog.csv) · [AI 机器目录](https://raw.githubusercontent.com/CGC0526/CGC-Rules/stable/ai/catalog.json) |
| 专项规则（含 82 个兼容版本） | 87 | [HaGeZi Light](docs/HAGEZI-LIGHT.md) · [Sukka IP](docs/SUKKA-IP.md) · [兼容版本](docs/COMPAT-INGEST.md) |
| 简名订阅入口 | 453 | [命名与旧链接](docs/NAMES.md) |
<!-- overview:end -->

以上为 v5.0.0 固定发布规模：1,690 个 ID；清单及全量回读均为 15,450 份（含清单）。当前订阅状态以正式清单为准。

</details>

<details>
<summary>版本清单与历史 Fixed 链接</summary>

**Stable**：跟随正式发布。 **Fixed**：固定到指定版本，适合复现与回退。

- [Stable 清单](https://raw.githubusercontent.com/CGC0526/CGC-Rules/stable/manifest.json)
- [5.0.0 Fixed](https://raw.githubusercontent.com/CGC0526/CGC-Rules/597b884959225f61055bf8f49bd924db5e27b8f3/manifest.json)
- [4.2.0 Fixed](https://raw.githubusercontent.com/CGC0526/CGC-Rules/b2abe38d65c79947e215747bff21b951acb7486c/manifest.json)
- [4.1.0 Fixed](https://raw.githubusercontent.com/CGC0526/CGC-Rules/106412606f774c16930a9fe70d18b0f97221a8ab/manifest.json)
- [4.0.0 Fixed](https://raw.githubusercontent.com/CGC0526/CGC-Rules/263397c128919b31b0d63ec27f3d2bb33d96d79d/manifest.json)
- [3.2.4 Fixed](https://raw.githubusercontent.com/CGC0526/CGC-Rules/ca4185ce92a25c310a3bc39c5afc4b6f6ea63d5c/manifest.json)
- [3.2.3 Fixed](https://raw.githubusercontent.com/CGC0526/CGC-Rules/badab0967cfaba9af3bdce151edf5823a10bfa29/manifest.json)
- [3.2.2 Fixed](https://raw.githubusercontent.com/CGC0526/CGC-Rules/72e55ef09e6bb17e9d6f878422c6781237099dd0/manifest.json)
- [3.2.1 Fixed](https://raw.githubusercontent.com/CGC0526/CGC-Rules/bc916db15fbd678004f6a8e661c1b3df24c70ca0/manifest.json)
- [3.2.0 Fixed](https://raw.githubusercontent.com/CGC0526/CGC-Rules/2f53301c9d28d75e41d944be9126580424adcaf3/manifest.json)
- [3.1.0 Fixed](https://raw.githubusercontent.com/CGC0526/CGC-Rules/02af85297473b76d6b8689a28626abb02fec728b/manifest.json)
- [3.0.0 Fixed](https://raw.githubusercontent.com/CGC0526/CGC-Rules/122060b62031ee6ba3d40b7be221f54ece21aaea/manifest.json)

</details>

<details>
<summary>各客户端订阅、迁移与维护</summary>

| 客户端 | 订阅目录 |
| --- | --- |
| Surge | [组合](https://github.com/CGC0526/CGC-Rules/tree/stable/Surge/combined) · [域名](https://github.com/CGC0526/CGC-Rules/tree/stable/Surge/domain) · [非 IP](https://github.com/CGC0526/CGC-Rules/tree/stable/Surge/non-ip) · [IP](https://github.com/CGC0526/CGC-Rules/tree/stable/Surge/ip) |
| Loon | [组合列表](https://github.com/CGC0526/CGC-Rules/tree/stable/Loon/combined) |
| Stash | [YAML](https://github.com/CGC0526/CGC-Rules/tree/stable/Stash) |
| Shadowrocket | [兼容列表](https://github.com/CGC0526/CGC-Rules/tree/stable/Shadowrocket/combined)（待实机复核） |
| Mihomo | [YAML](https://github.com/CGC0526/CGC-Rules/tree/stable/mihomo) |

- 细分规则优先于地区兜底；聚合包与成员不必重复导入。广告、追踪规则按需启用。大陆兜底规则和海外兜底规则各保留一套，可单独订阅，不依赖其他专项。地区是规则的覆盖范围，不保证实际访问、策略命中或全网覆盖。见[地区兜底说明](docs/REGIONAL-FALLBACK-V324.md)。
- 自 v4.1.0 起，22 个地区补充版 Stable 入口已退役。按[替换表](profiles/retired-regional-paths.json)中的 replacement 将 mainland-fallback、overseas-fallback 改为同端同格式的 mainland-regional、overseas-regional。新范围更广，请放在专项规则之后。
- 自 v3.2.4 起，Stable 停用 278 条旧 `-domains` 别名，按[迁移对照](profiles/retired-short-paths.json)中的 `replacement` 换用同客户端、同格式的地址。旧版 Fixed 不变。
- [正式订阅退役与回退](docs/RETIREMENT.md)
- [设计标准](DESIGN-STANDARD.md) · [架构](ARCHITECTURE.md) · [维护](MAINTENANCE.md) · [发布与回退](RELEASE.md) · [交接](HANDOFF.md)
- [架构记录](docs/V3.md) · [验收](docs/AUDIT.md) · [发布复审](docs/OPTIMIZATION-V31.md) · [覆盖深度](docs/DEPTH.md) · [兼容性](docs/COMPATIBILITY.md)

</details>

## 许可

本仓库自有代码采用 [MIT 许可](LICENSE)。第三方数据保留各自来源与适用许可。

[来源与许可说明](docs/SOURCES.md)

## 引用仓库与致谢

感谢 [v2fly/domain-list-community](https://github.com/v2fly/domain-list-community)、[Telegram](https://core.telegram.org/resources/cidr.txt) 及[相关项目](docs/SOURCES.md)与原作者。

**图标出处：** [CGC Icons](https://github.com/CGC0526/CGC-Icons)

## 免责声明

1. **独立项目。** 本项目为独立维护的规则集，与所列应用、品牌及客户端的开发者或运营方无隶属或背书关系。
2. **许可与出处。** 自有代码及第三方数据分别遵循适用许可；转载时请保留适用的版权和署名声明。
3. **按现状提供。** 保证及责任边界见 [MIT 许可](LICENSE)。不保证覆盖全部业务、地区和版本，也不保证外部链接持续可达或全部客户端兼容。
4. **导入与使用。** 使用前备份配置，并先在配置副本测试关键功能；未经真机验证的项目见[兼容性](docs/COMPATIBILITY.md)。
5. **反馈。** 通过[问题反馈](https://github.com/CGC0526/CGC-Rules/issues)提交，注明版本、客户端及脱敏复现条件；勿公开私人配置或敏感信息。
