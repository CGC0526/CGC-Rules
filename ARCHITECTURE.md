# 架构

1. sources/lock.json 固定 v2fly 提交和 Telegram 数据指纹。sources/data 保存原始快照供离线复现，绝不递归执行 include 或外部文件。sources/research.json 是项目调查记录。
2. rules/services.tsv 为按空白分列的人工选择表。依次是永久 ID、竖线分隔的别名、证据键、一个或多个选择器。等号前缀限定精确域名，普通标签代表后缀。IP 由独立的网段文件注入，证据键以 @ 开头时必须在 overrides/evidence.json 登记。
3. build/compile.py 加载并验证 SHA、语义和归属。规范记录为 owner、type、value、options、source、version、status。provenance.json 为完整逐条导出。v2fly 键对应 data 下同名文件。人工项版本对应复核批次。新增参数必须扩展编译器与独立解码器。
4. profiles/order.json 表示单项参考顺序，groups.json 只聚合成员，labels.json 提供名称。overlaps.json 的四元组为细分 ID、细分值、父 ID、父值，批准理由均为细分优先。聚合内同策略才去除被父项完全覆盖的子项。不同组保持独立，禁止把多个不同策略压成单组。
5. formats 按能力输出。tests/check.py 独立解码、模拟匹配、检查重建。compile 使用临时 dist 目录，禁止在那里存放其他文件。
6. Git 分支 main 维护源码，candidate-* 供核验，verified-* 或版本标签保留验收版本，stable 指向发布树。web/index.html 在线读取清单，已验收版本的 manifest 和来源记录作为网站本地备用快照。固定地址使用产物 Git SHA，避免在同一清单内递归引用自身。

7. AI 目录按同一编译数据生成：ai/catalog.json 为 ID/别名及分片索引，ai/domains.json 按精确/后缀/IP 分类，ai/details/ 按 ID 首字符分片。全部作为 manifest 内的普通校验文件，不增加客户端订阅计数。路径从实际输出中取得，Schema 3 与历史入口保持不变。Fixed 引用验收产物而非源码；详情来源和设备状态不作推断。见 [AI 调用](docs/AI.md)。

## 工程边界与操作入口

已锁输入、未来上游候选和正式产物分离；来源门禁及现行操作以 [来源门禁](docs/SOURCE-GATE.md)、[维护](MAINTENANCE.md)、[发布](RELEASE.md) 为准。架构定义不另行改写审批或验证机制。
