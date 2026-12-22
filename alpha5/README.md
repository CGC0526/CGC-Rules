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
