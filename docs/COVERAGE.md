# 4.0 开发版 · 订阅组合覆盖检查

在仓库根目录完成 python build/compile.py 后，按实际顺序列出客户端 combined 或 classical 文件名（去掉 .list）。第一个参数是需要保留的目标，后面是拟选订阅。支持 manifest 中的短名。

~~~bash
python build/coverage_map.py --client Surge mainland-plus mainland-regional --detail > migration.json
python build/coverage_map.py overseas-regional translate global-plus overseas-fallback --require-domain-cover
python tests/check.py CoverageTests
~~~

每个文件先与本地清单摘要核对。inputHash 绑定目标、输入名、内容摘要与顺序，不能替代发布来源验证。严格模式退出码 1 表示至少有一项局部或无覆盖，2 表示输入错误，0 仅表示域名目标均被包含。此命令只跑一个方向。双向及网段核验使用下方 scope_report.py。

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

## 4.0.0 首轮开发基准（上游同步前）

与 3.2.4 对比，新增的 www.boj.or.jp 和 www.ucla.edu 让海外独立表的 boj.or.jp、ucla.edu 从无交集变为部分覆盖。对照两份逐行结果仅此两项不同。无交集调整为 9067，局部调整为 386。两个宽后缀均未加入单项。

新增 173 个精确网站入口，分为医学 34、高校 79、金融与经济数据 35、国际组织和公共科研文化 25。按官网地址独立核定，不包含机构全部子域、登录跳转、App 或附属系统。仅加入新的可选组合，保留原组合的成员关系。来源见 overrides/evidence.json，分类标记为 website-entry-only。

Apple 更新的 8 个精确主机对照锁定的 sources/data/apple-update 和 [Apple 官方主机表](https://support.apple.com/en-us/101555) 核定。更新目录、下载及附加组件的精确主机会先匹配 apple-update，子域仍由原有 Apple 规则处理。两个下载组合会随之改变。未指定用户策略。详见 tests/routes.json。

生成格式继续兼容清单 schema 3，仓库版本与清单格式版本独立。发布须完成原审批和双地址回读。此文档仅描述开发分支，不能作为正式发布记录。

## 独立订阅验收

先按声明的用途验收每个独立集，随后再测组合。查询 ai/catalog.json 的 aliases 得到全部 ID，再读取各自 selection。只有明确指定永久 ID 才使用单值查询。比较用途、原生来源语法、平台及格式后选择一个完整推荐格式。AI 目录的 detail 指向实际文件路径映射。反查 ai/domains.json 时唯一归属为 ID，多重归属为 ID 数组。

~~~bash
python build/selection.py 'AI · SukkaLab 兼容原版'
python build/selection.py apple-cn-cdn --id --client Surge --order apple-cn-cdn overseas-regional
python tests/check.py IndependentContract
python build/scope_report.py youtube /path/to/local-sample.json --client Loon
~~~

stage 10 的专项先于 stage 20 的地区兜底，最后才是客户端最终规则。priority 按升序，before 为建议后置的 ID。原生拒绝预匹配、DNS、参数与逻辑条件需单独验证。standalone 描述独立交付的设计范围，不证明所有业务已实测。regional-supplement 是可选派生工具，依赖前置专项，同地区独立版与其互斥。新增交集须复核来源、方向、受影响业务与优先顺序，先记录原因并人工审核，不能削减正式单项规避报错。

样本为本地 JSON 二元数组列表，例如 [["DOMAIN","www.youtube.com"],["DOMAIN","account.apple.com"]]。不提交参考原文或私人记录。报告分别列出 standalone 单集、repository 该客户端仓库全部可比合并表与 device 真机证据。均按唯一选择器统计，双向区分完整、局部与无交集，IPv4、IPv6 分开按地址区间并集核对。排除项单列，不比较关键词、ASN、正则、附加参数等不可等价表达项。反向多出匹配不自动判错。真机未测填 unverified 和 null，实际导入需另记客户端版本、设备、策略顺序和脱敏命中证据。

历史对照仅作说明。v3.2.4 的 YouTube 单项覆盖 22/182，全库 182/182，真机未知。计数来自七包 684 组旧版对照，不能作为 4.0 结论或扩充依据。正式发布后由 DOT 重新比对 OpenAI、Apple 账户与推送、大陆兜底和其他覆盖缺口。

## 2026-12-20 上游同步复核

- HaGeZi Light 2026.1219.2303.16 的精确主机新增和移除各 37 个，总计 92088 个。GPL 许可摘要相同，README 差异限于数字，保护清单无交集。nr.mi.com 与小米通用域名相交，ttdl-ads.b-cdn.net 与海外独立版相交。过滤包保持可选，检查拒绝预匹配和误拦截，不自动加入基础版。
- GeoSite 202612192203 的 55 组对照仅两组改变。Vercel 增加 5 个后缀，境外 AI 增加 8 个后缀，均与锁定的生产方转换结果一致。v0.app 同时出现在两组，按实际用途选定优先级，不能以跨集重叠为由删除。
- 海外补充版与 Vercel 共享 v0.com 和 turborepo.dev。保留原补充版范围，先加载 Vercel 专项，再加载地区兜底。overrides/regional-overlaps.json 按归属、匹配类型、值和派生项逐条登记。登记失效、不同归属或范围改变须重新复核。其他地区表与正式单项未删减。
- 海外独立版与补充版加全部核心和 Loon 兼容项的静态差异仅两条。vercel-insights.com 从无交集变为完整覆盖，vercel-storage.com 从局部变为完整覆盖。更新后无交集 9066，局部 385。国内差异不变。此项不代替独立订阅测试。
