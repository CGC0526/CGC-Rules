# 5.0 Alpha 1 · 只读档案试验

在仓库根目录中使用 Python 3.12 和已签名的 v4.2.0 Fixed 检出目录。先验证发布证明。输出参数应指向全新目录，不能放在 Fixed 内。当前工具只接受固定清单摘要。

```sh
export FIXED=/path/to/verified-fixed
python -m alpha5.catalog "$FIXED" /tmp/cgc-alpha1-new
python -m unittest alpha5.test_catalog
```

## 适用范围

- baseline.py 逐项验证清单并从核心 provenance、组成员、地区 TSV、HaGeZi、Sukka 和兼容快照回放订阅。复用现有编译模块，仅证明冻结输入可复现。独立语义测试和原始来源检查继续保留。
- cards.json 覆盖服务、聚合和特殊条目。schema 1 为旁表版本，manifest 仍为 schema 3。服务的来源键、证据和输入路径由正式产物生成。聚合经 members 追踪，特殊条目经 inputs 追踪。空 capabilities 代表尚未建模。
- pilot.json 列出首批五项的已发布选择器。ownership、evidence、standalone、repository、ordered、device 分开记录。初始状态只能为 unknown。后续接收 DOT 业务证据时须单独验证，不从域名归属或编译成功推定业务通过。
- impact.json 反查输入键、特殊文件、复用关系和 GeoX 比较依赖。outputs 表示潜在影响，不代表内容实际变化。未覆盖所有动态引用、授权传递、短链、编译器和网站索引，禁止用于缩小发布检查。缺少映射不能推断独立。

本工具不触发上游下载、不修改发布清单、不替代原有 Verify。发布、合并及启用自动 PR 不在本阶段范围内。

## 首批证据离线复核

安装开发测试依赖 jsonschema 4.x。PILOT_ZIP 使用原始首批五项交接压缩包，不能重新打包。该文件由维护者私下提供，不进 Git，不放入公开流水线。缺少附件时仍可独立运行上面的基线测试。

```sh
export PILOT_ZIP=/path/to/pilot.zip
python -m alpha5.evidence "$FIXED" "$PILOT_ZIP" /tmp/cgc-evidence-new
python -m unittest alpha5.test_catalog alpha5.test_evidence
```

card.schema.json 约束基础档案。未完成来源复查前不提升能力状态。evidence.py 专用于首批归档回放，固定输入摘要及参考顺序，不能直接接收第二批。published 指基于正式版的观察，candidate49 是 afc9a6e 两个主机的独立模拟。只比较不带选项的 DOMAIN 和 DOMAIN-SUFFIX。通配样本只接受覆盖整个范围的后缀。首命中仅限参考顺序，未知主机不计入已验证项。测试不能证明外部材料真实性、客户端真实策略或设备行为。

## 第二批与单选择器复核

在仓库根目录运行。SECOND_ZIP 指向原始第二批 ZIP。压缩包和证据不提交仓库。复核工具按名单读取 01、03、07 和内部校验清单。第二批另绑定已审阅的包摘要。其他名单需要独立确认输入真实性，不能仅信包内摘要。

```sh
python -m alpha5.batch "$FIXED" "$SECOND_ZIP" alpha5/second.txt /tmp/new-batch-report
python -m unittest alpha5.test_batch
```

限 4.2.0 单精确或单后缀、五端推荐格式、相同列名及受支持的可比谓词。每项必须有选中主机、sub. 子域和 .invalid 反例。按样本类型分组，五端齐全。七维输出区分静态结果和业务未知。仅显示显式可比域名，未模拟 DNS、IP、脚本或最终拒绝。来源 URL 与证据绑定不代表内容或许可审核。现阶段不能自动批准更新。

## Alpha 2 · 离线顺序回放

从仓库根目录运行，THIRD_ZIP 指向第三批原始证据包，输出目录须不存在。

```sh
python -m unittest alpha5.test_trace
python -m alpha5.trace "$FIXED" "$THIRD_ZIP" /tmp/cgc-third-report
```

trace.json 按客户端和去重主机输出，ranked 仅列参考顺序内的命中，outside 不参与首选。trialFirst 模拟仅向 gmail 和 wechatpay 单集各加两条精确域名，不重编聚合或推荐格式。178 个主机 × 5 端，20 个首命中变化。保留 mailweb、shared-google、wechat-pay-api 原有分工。s.mzstatic.com、hamivideo.hinet.net 和 track.sohu.com 均先命中细分集合，后者需核对实际策略。未推断设备行为。移除试验只需停用此命令。

## Alpha 2 · 第四批聚合影响

python -m alpha5.impact "$FIXED" "$FOURTH_ZIP" /tmp/new-b4-impact
python -m unittest alpha5.test_impact

第四批固定证据包和全新输出目录。audit.json 为五端静态校验，impact.json 中 regression 各列为客户端、主机、当前与假设首命中。trace 中 directFirst 仅模拟 sourcehut 增加精确 meta.sr.ht，unionAdded 按成员关系推算并集增量，不含聚合排除、编译去重或输出格式转换。未写入生产规则，未验证设备。确认语义前须在隔离构建中复核实际产物。来源编号仅验证关联，未全面复核网页。

## Alpha 2 · SourceHut 隔离编译

python -m alpha5.shadow "$FIXED" /tmp/new-sourcehut-shadow

从固定版 provenance 在内存中追加单条 DOMAIN,meta.sr.ht，调用原聚合去重与五端格式生成函数。全量比对普通订阅路径，逐个移除新增行校验原始摘要。特殊订阅只做基线回放。输出仅含计数、路径和摘要等审计信息，不修改母库、发布清单或订阅。未执行客户端联网测试。

B4R-02 修正：按 Fixed shortPaths 补算 global-plus 兼容路径。27 份规范订阅与 9 份兼容副本合计 36 份，兼容副本不重复计入推荐格式。只统计订阅，另有元数据和 manifest 需全构建检查。运行 python -m unittest alpha5.test_shadow 时设置 FIXED。

## Alpha 3 · 第五批与精确候选初筛

python -m alpha5.intake "$FIXED" candidates.json
python -m unittest alpha5.test_intake

输入示例 [{"id":"sourcehut","host":"meta.sr.ht","action":"add","kind":"DOMAIN","verified":true,"evidence":"B4R-SH-01"}]

每项独立检查。verified 由复核者提供，程序只检查声明与证据编号存在，不验证来源正文。已有其他参考首命中即保守暂缓。possibleGroups 仅为成员关系，未编译。所有结果均禁止自动发布。fifth.txt 用于第五批 20 项只读调查，收到证据后再校验原包。

## Alpha 3 · 第五批验收与通用精确增量编译

python -m alpha5.fifth "$FIXED" "$FIFTH_ZIP" compare.json /tmp/new-b5-review
python -m alpha5.delta "$FIXED" alpha5/fifth-trial.json /tmp/new-b5-delta
python -m unittest alpha5.test_fifth

compare.json 来自 GitHub 固定 commit compare，保留原始字段。对照 source lock、候选五端静态命中、参考顺序与组成员、shortPaths。仅能判断直接登记的源文件影响，对 include、其他上游、间接依赖仍需审查。delta 在内存重编普通订阅，限制候选在五端当前均无可比命中，校验删除新增行后原文件字节及顺序完全一致；含 shortPaths。特殊订阅只重放基线，元数据及 manifest 未重新生成，不能用于发布。fifth-trial.json 是 CERN 4 项与 Snapcraft 6 项的审查输入，非正式规则。六批 roster 分开；收到第六批证据后独立登记哈希。

## Alpha 3 · 第六批及跨批交叉编译

python -m alpha5.sixth "$FIXED" "$SIXTH_ZIP" "$UPSTREAM_COMPARE" /tmp/new-b6-review
python -m alpha5.delta "$FIXED" alpha5/combined-trial.json /tmp/new-combined-review
python -m unittest alpha5.test_sixth

第六批包的完整登记摘要及成员均核验。五端独立计算 B6 的22个候选，以及 B5R 的54份订阅、8份元数据摘要、5个服务的 renderKey/outputKey 和260条样本。元数据用 Fixed 与实际隔离输入重建。manifest仅对报送范围及服务结构做对照，生成时间不同，未复原候选manifest字节。需要固定源码的原始 build/compile.py 字节，不能以文本导出附加换行改变摘要。combined-trial.json 含12项独立候选，从未有可比域名命中的精确主机入手，一次核对90份规范路径、9份兼容路径；未重建该联合候选的元数据和manifest。第七批单列20项，证据返回再固定摘要。所有试验均不可发布。

## Alpha 3 · 第七批完整交叉验收及地区门槛

python -m alpha5.seventh "$FIXED" "$SEVENTH_ZIP" "$UPSTREAM_COMPARE" /tmp/new-b7-review
python -m alpha5.regional_trial "$FIXED" "$SEVENTH_ZIP" /tmp/new-regional-review
python -m alpha5.gap_audit "$FIXED" /tmp/new-gap-review
python -m unittest alpha5.test_seventh

B7 20 项、24候选、22相关别名。B6R候选的99份订阅、12份元数据、440条样本和完整manifest（含报告中实际generated）均可独立重建对账。原版地区门槛仍为大陆4、海外118。五端重现当前108、B5R 118、B6R 119；门槛失败，因此联合候选不能发布。regional_trial 仅在内存按精确主机和现有服务根的区域参考试算，保留来源锁与旧行顺序。单项试算为118、12项合理归属假设为108，大陆聚合缺口3不变。12项仅为待审假设，不是区域归属证明、交易策略或发布授权。禁止为满足阈值把共享/历史/不明确域自动划入某地区。正式区域补强需单独证据/版本/许可/测试，并保持已有源快照可审计。
原有108个海外对照缺口在大陆独立地区集合也未获完整可比命中（均absent）：63个.cn域名后缀、13个命中共享命名空间排除列表、32个其他；10条精确、98条后缀。标签只负责调查分组。以逐条证据判定应补、合理排除或未决的独立覆盖为目标，不能根据全球聚合和海外地区对照值直接决定域名归属。
