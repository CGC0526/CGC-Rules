# 4.0 开发版 · 订阅组合覆盖检查

在仓库根目录完成 python build/compile.py 后，按实际顺序列出客户端 combined 或 classical 文件名（去掉 .list）。第一个参数是需要保留的目标，后面是拟选订阅。支持 manifest 中的短名。

~~~bash
python build/coverage_map.py --client Surge mainland-plus mainland-regional --detail > migration.json
python build/coverage_map.py overseas-regional translate global-plus overseas-fallback --require-domain-cover
python tests/check.py CoverageTests
~~~

每个文件先与本地清单摘要核对。inputHash 绑定目标、输入名、内容摘要与顺序，不能替代发布来源验证。严格模式退出码 1 表示至少有一项局部或无覆盖，2 表示输入错误，0 仅表示域名目标均被包含。反向再跑才能检查单表是否扩大范围。

明细每行依次为目标、状态、最早完整覆盖证据、局部证据。证据依次为从零开始的订阅位置、名称、规则类型与值。covered 表示整条目标被包含，partial 表示仅有交集，absent 表示无交集。earlierPartial 统计更早被部分接管的后缀条数。每类仅给出一条证据。excluded 单列未比较的类型。不同策略、IP、DNS、其他客户端和设备实测需另行复核。

## 维护

CI 用 tests/check.py 锁定 v3.2.4 的四组有向差异。国内和海外精选换独立版各有 4 和 118 条无交集。独立版与全部单项、兼容表加对应补集相比，各有 1708 和 9069 条无交集，29 和 384 条局部覆盖。全选仅用于诊断。

出现差异时在新旧两个工作树运行 test_regional_delta 中同样的 report 调用，对比 rows 中目标与状态，说明每项变化的归属和影响。审核通过再更新对应 baseline。不得自动接受新摘要。已覆盖项删除、策略变化和新增宽匹配还需依赖独立的连续性与范围审查。

## 五端检查和首批复核

默认使用 Loon。通过 --client 选择 Surge、Loon、Shadowrocket、Stash 或 mihomo。仅解析仓库生成的合并格式，遇到未知 ID 或带未支持参数的域名规则直接退出。不同客户端的可用专项列表各有差异。

~~~bash
python build/service_review.py > review.json
~~~

对全部核心服务、组合及地区表比对五端合并文件的行序、类型、值、数量和摘要。profiles/review-v4.json 固定首批 300 个永久 ID。earlierOverlaps 按 profiles/order.json 提供前置匹配证据，before 列出应当后置的服务。两者均不代表实际策略错误。

sourceReview 仅对锁定原文件中的显式域名选择器作差集，保留属性。其他指令只计数，不展开 include。人工来源和网络项返回 null。不同服务可引用同一源，不能把条目之和当作缺失域名数。Google FCM 的 dev、staging 两个主机和 GitHub Copilot 的两条遥测主机保持隔离。Netflix 的 fast.com 需先复核测速归属，专属边缘主机需要独立业务证据。业务和设备状态保持未验证。

## 4.0.0 开发基准

与 3.2.4 对比，新增的 www.boj.or.jp 和 www.ucla.edu 让海外独立表的 boj.or.jp、ucla.edu 从无交集变为部分覆盖。对照两份逐行结果仅此两项不同。无交集调整为 9067，局部调整为 386。两个宽后缀均未加入单项。

新增 173 个精确网站入口，分为医学 34、高校 79、金融与经济数据 35、国际组织和公共科研文化 25。按官网地址独立核定，不包含机构全部子域、登录跳转、App 或附属系统。仅加入新的可选组合，保留原组合的成员关系。来源见 overrides/evidence.json，分类标记为 website-entry-only。

Apple 更新的 8 个精确主机对照锁定的 sources/data/apple-update 和 [Apple 官方主机表](https://support.apple.com/en-us/101555) 核定。更新目录、下载及附加组件的精确主机会先匹配 apple-update，子域仍由原有 Apple 规则处理。两个下载组合会随之改变。未指定用户策略。详见 tests/routes.json。

生成格式继续兼容清单 schema 3，仓库版本与清单格式版本独立。发布须完成原审批和双地址回读。此文档仅描述开发分支，不能作为正式发布记录。
