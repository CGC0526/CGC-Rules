# 规则名称与订阅地址

显示名和新订阅文件名只写服务、类别、区域或匹配范围，不在名称中堆叠来源或原生兼容标签。例如：

- 首选链接的文件名不必再重复写 `-domains`，例如 `netflix.list`、`spotify.list`。IP 文件保留 `-ip`，不能与域名规则互换。
- `microsoft-cdn.list`、`stream-us.list`、`domestic-ip.list` 这类已经清晰的名称不动；下载域名和通配／正则仍按不同格式引用。
- 五个客户端的首选地址遵守同一原则，客户端格式由目录及扩展名区分；规则内容、匹配类型和既有路径不变。

从 v3.2.3 起，Surge、Loon、Stash、Shadowrocket、Mihomo 的首选订阅不再使用 `-domains` 文件名后缀。例如 `Surge/short/combined/netflix.list`、`Surge/short/domain/download.list` 和 `Stash/short/classical/netflix.yaml`。首选地址分客户端和格式目录，避免覆盖已存在但覆盖范围不同的同名规则。v3.2.3 同时兼容原 `-domains` 链接。

从 v3.2.4 正式发布开始，278 个带 `-domains` 的旧 **Stable 别名**停止更新并移除；使用这些地址的配置须换为同端同格式的首选地址。新地址与退役前对应文件逐字节相同。其他地址、永久 ID 和已经发布的历史 Fixed 版本不变，不能通过改旧提交移除历史文件。

发布清单的 `retiredPaths` 是逐条旧址→新址的对照，`profiles/retired-short-paths.json` 保存获准的精确范围及上一个正式产物摘要。网站默认复制短地址；AI 目录优先选同端同格式的 `shortFormats`，原生 `formats` 路径不变；CSV 的 `Name`、`ShortStable`、`ShortFixed` 是显示与短地址列。

来源、许可证和匹配资料仍保存在源锁、版本清单、规则原文及审计文档。**应用自身显示的 URL 域名不是规则名，仓库不能替应用隐藏它。**

短名按发布链接维护。确需再次改名时，把已发布旧短主干放入 `profiles/names.json` 的 `formerStems`，不能静默丢弃。仅在所有者批准、替代链接同端同格式且逐字节一致、并以准确清单登记后，允许明确退役；检查仍拦截其它路径消失，新旧线上状态分别验证。

## 命名参考

- [Sukka 目录](https://ruleset.skk.moe/)：文件名写服务或用途，域名、非 IP 和 IP 为不同目录；借鉴类型分层，不靠扩展名猜规则内容。
- [blackmatrix7 的 Loon 目录](https://github.com/blackmatrix7/ios_rule_script/tree/master/rule/Loon/Apple)：服务名单独成立，只有同服务的不同版本才有后缀；借鉴按真实匹配范围区分。
- [xkww3n 的生成目录](https://rules.xkww3n.cyou/)：同一短主干可复用到不同格式，借鉴小写连字符形式，不把客户端或来源揉进名称。
- [可莉的公开索引](https://github.com/luestr/ShuntRules)：目录先列服务，不在名称里重复来源；仅参考索引习惯，不导入或改动可莉规则。
- [V2Fly 分类](https://github.com/v2fly/domain-list-community/tree/master/data)：用途与地域用真实限定词，避免模糊的“完整版”“官方版”以及没有实际区别的后缀。

本库新入口使用“服务或用途 + 必要范围”，仅当名字不够分辨版本时才加限定。显示名可采用习惯品牌写法或简短中文，文件名统一小写，格式由路径与扩展名表达。

短名别名退役与正式规则集退出是两类不同审核，正式 ID 的范围及历史 Fixed 验证见[正式订阅退役与回退](RETIREMENT.md)。
