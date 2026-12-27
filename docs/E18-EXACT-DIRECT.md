# 5.0.0 · E18 精确国内业务优先规则

E18 增设的独立规则 `cn-business-direct`（4 条 DOMAIN，不含 DOMAIN-SUFFIX）：
support-cn.samsung.com.cn、www.acer.com.cn、www.ikea.cn、consumer.panasonic.cn。
CGC 2026-12-27 批准这四条 DIRECT。原 Global、Mainland 和品牌集合保持独立、原字节不变；
不得将新集并入聚合、扩展父域或更改其他路由。

v5.0.0 已正式发布。日常订阅使用 Stable，固定复现使用正式产物 `597b884959225f61055bf8f49bd924db5e27b8f3`；不再使用 Beta 分支作为订阅入口。在现行 Global 前插入单条策略订阅；
原专项相对次序不变。客户端配置不属于此仓库，未经 CGC 同意不修改。

- Surge: `RULE-SET,<固定产物>/Surge/combined/cn-business-direct.list,DIRECT`
- Loon: `<固定产物>/Loon/combined/cn-business-direct.list, policy=DIRECT, tag=CN-Business-Direct, enabled=true`（Remote Rule 中放 Global 前）。
- Shadowrocket: `RULE-SET,<固定产物>/Shadowrocket/combined/cn-business-direct.list,DIRECT`
- Stash/Mihomo: 采用对应 classical YAML rule-provider（behavior: classical），在 Global rule-set 前插入 `RULE-SET,cn-business-direct,DIRECT`。
  可选 domain 格式只含 4 个精确匹配，无 +. 前缀。

如完整配置本地或插件优先级更早遮挡，由 Cherry 在独立环境核验；不要自动改写用户当前配置。
原固定 7f37b769189b4950716d42c4ef3dbd4681bb7ad3 与 E18 修订产物 56613e930ed9f8c492a70cb6b3c6f5cfb792f67d 仅作历史证据。正式发布验收见 [AUDIT](AUDIT.md)。未经所有者另行批准，不修改私人配置、发布新版本或退役订阅。
