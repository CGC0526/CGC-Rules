# iOS 兼容边界 · 2026-12-18

版本是资料可见值。没有安装包签名、当前 TestFlight 分发资格或真机抓取证据，均不可当作最低兼容版本。内部测试构建号来自 12 月 16 日维护快照，未公开任何账户或邀请信息。

| 目标 | 商店可见 / 测试参考 | 输出与入口 | 限制 |
|---|---|---|---|
| [Surge](https://apps.apple.com/us/app/id1442620678) | 6.1.0 / 6.100.0 (4059) | [DOMAIN-SET / RULE-SET](https://manual.nssurge.com/rules/ruleset.html) | domain 纯域名，non-ip 逐行类型，ip 单独 CIDR，combined 合并 |
| [Loon](https://apps.apple.com/us/app/id1373567447) | 3.5.4 / 3.5.5 (1029) | [订阅](https://nsloon.app/docs/Rule/sub_rule/) | 默认 combined，混合集另有拆分。[通配](https://nsloon.app/docs/Rule/) 1008+ 不纳入 |
| [Stash](https://apps.apple.com/us/app/id1596063349) | 5.1.0 / 5.2.0 (1386) | [YAML](https://stash.wiki/rules/rule-set) | domain、ipcidr 和 classical。未构建 MRS |
| [Shadowrocket](https://apps.apple.com/us/app/id932747118) | 商店检索见 2.2.93 / 公告参考 2.2.94 (3544) | 独立 combined | 现行 TF 与完整官方语法未确认。四种行的实际导入尤其 IPv6 均待测 |
| [mihomo](https://wiki.metacubex.one/config/rule-providers/content/) | Linux v1.19.35 发布 CI 已加载 2528 份（3.0.0），无统一 iOS 版本 | YAML 三类 | 不保证任意旧 Clash 或外壳，需记录内核号 |

## 映射表

| 母库 | 通用逐行和 classical | Surge domain | YAML domain | ipcidr |
|---|---|---|---|---|
| 精确 | DOMAIN,host | host | host | 不适用 |
| 后缀含根 | DOMAIN-SUFFIX,host | .host | +.host | 不适用 |
| IPv4 | IP-CIDR,net | 分文件 | 分文件 | net |
| IPv6 | IP-CIDR6,net | 分文件 | 分文件 | net |

分文件模式只在该类型非空时生成。对策略、扩展参数、关键词、通配、正则、ASN、逻辑、UA、进程和客户端专用类型不做降级转换。公开母库未包含这些类型。私有配置的原有规则保持原位。普通 first-match 受 [Surge 预匹配](https://manual.nssurge.com/rules/overview.html) 影响，标记后的 REJECT 家族在 DNS 或 TCP 阶段可先行拒绝，靠前白名单未必能覆盖。no-resolve 会跳过尚无解析结果的 IP 子规则。extended-matching 可能进一步命中 SNI 或 HTTP Host。两者均不自动附加。其他客户端不可照搬这些选项。

## 设备验收

每个版本新建副本导入，记录系统、内核版本、实收条数与导入错误。先跑 tests/routes.json 和 overrides/protect.txt。按实际策略核对根域、子域、伪后缀、IPv4/6、APNs、支付登录、云盘同步、学术与 Emby 登录。清空 DNS 缓存，在 Wi-Fi 与蜂窝分别比较未解析域名、直连 IP、预匹配开关、扩展匹配开关。记录冷载、重载峰值内存、DNS 次数及匹配 P50/P95。仅提交匿名化结论。
