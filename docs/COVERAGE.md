# 4.0 开发版 · 订阅组合覆盖检查

在仓库根目录完成 python build/compile.py 后，按实际顺序列出 Loon/combined 文件名（去掉 .list）。第一个参数是需要保留的目标，后面是拟选订阅。支持 manifest 中的短名。

~~~bash
python build/coverage_map.py mainland-plus mainland-regional --detail > migration.json
python build/coverage_map.py overseas-regional translate global-plus overseas-fallback --require-domain-cover
python tests/check.py CoverageTests
~~~

每个文件先与本地清单摘要核对。inputHash 绑定目标、输入名、内容摘要与顺序，不能替代发布来源验证。严格模式退出码 1 表示至少有一项局部或无覆盖，2 表示输入错误，0 仅表示域名目标均被包含。反向再跑才能检查单表是否扩大范围。

明细每行依次为目标、状态、最早完整覆盖证据、局部证据。证据依次为从零开始的订阅位置、名称、规则类型与值。covered 表示整条目标被包含，partial 表示仅有交集，absent 表示无交集。earlierPartial 统计更早被部分接管的后缀条数。每类仅给出一条证据。excluded 单列未比较的类型。不同策略、IP、DNS、其他客户端和设备实测需另行复核。

## 维护

CI 用 tests/check.py 锁定 v3.2.4 的四组有向差异。国内和海外精选换独立版各有 4 和 118 条无交集。独立版与全部单项、兼容表加对应补集相比，各有 1708 和 9069 条无交集，29 和 384 条局部覆盖。全选仅用于诊断。

出现差异时在新旧两个工作树运行 test_regional_delta 中同样的 report 调用，对比 rows 中目标与状态，说明每项变化的归属和影响。审核通过再更新对应 baseline。不得自动接受新摘要。已覆盖项删除、策略变化和新增宽匹配还需依赖独立的连续性与范围审查。
