# 规则名称与订阅地址

显示名和新订阅文件名只写服务、类别、区域或匹配范围，不在名称中堆叠来源或原生兼容标签。例如：

- `speedtest-domains.list`、`spotify-domains.list`：域名范围；同服务独立版本继续可单独使用。
- `netflix-domains.list` 与 `netflix-ip.list`：区分匹配范围，不把两种规则互换。
- `microsoft-cdn.list`、`stream-us.list`、`domestic-ip.list`、`download-domains.list`。
- 原来已经简洁的名称继续使用。其他端保留其原有可导入格式和后缀。

短地址与同一客户端、同一格式的旧地址逐字节相同。旧路径、永久 ID、以前的 Fixed 版本全部保留；旧配置不必换链。网站默认复制短地址，详情保留旧地址。AI 目录优先选同端同格式的 `shortFormats`，原 `formats` 长期稳定；CSV 的 `Name`、`ShortStable`、`ShortFixed` 是显示与短地址列。

来源、许可证和匹配资料仍保存在源锁、版本清单、规则原文及审计文档。**应用自身显示的 URL 域名不是规则名，仓库不能替应用隐藏它。**

短名按发布链接维护。确需再次改名时，把已发布旧短主干放入 `profiles/names.json` 的 `formerStems`，不能静默丢弃。新名字的冲突、产物摘要与连续性由构建及回归检查。
