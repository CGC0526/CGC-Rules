# 综合维护验收单（v5.0.3 控制）

基于 #78 4952bde6，保留原草稿。综合稿包含其提交，不应分别合并。DOT 核最终树和工作流权限，CGC 独立批准后方可操作。无新 cron。

## A · E05 S03 R01 R02（每次工程改动及源旋转，Codex/DOT）

#78 的 GRAPH_HASH 即使只新增文档也失配。此稿只允许原 #78 精确工程图作为历史种子例外，综合树不能借 v5.0.3 直接旋转。后续以正式旧源码和产品为边界，检查 stable、candidate-X、verified-X、vX 标签，签署的 receipt 与 manifest 分别核 GitHub 仓库、release.yml、main 和 source digest。比较两棵完整树，只有四个普通来源文件和合法 VERSION 可不同。原 alias、许可、保护、GeoX 与在线七族门禁继续生效。新业务、文档或测试先走无源变化的正常审核。promotion.product_change 禁止仅版本或文档发版，所以须等下一次确有订阅变化且不改来源的获批发布。急需联合更新时另审精确授权、旧新业务×旧新锁四组重建，不能改常量消除阻断。

沿用 owner 和 triggering_actor 双检查。核准收据摘要须在 restore、promote、附件前保持一致。签名主体包括两文件，逐文件验签。读取方需 contents/attestations read；发布方沿用 id-token、attestations write。Release 附件与 Git ref 不支持跨资源原子事务。先查唯一附件、缺失才传、轮询状态并下载比对，重试只允许同一批准材料，禁止覆盖冲突或 starter 残件。Stable 最后按原 lease 切换。权限不足、签名或正文缺失、历史引用异常均停。历史 v5.0.3 只核固定收据及原始对象，不补写旧附件。非生产模拟不算真实签名。发布前需验证真实签名能力与故障重试。

## B/D · C01 C02 E02 W03（PR及周审，DOT）

按 manifest 的 id、aliasOf 和 client/format 对账。Surge、Loon 中 combined/adobe.list 与 combined/docker.list 是核心，short/combined 下同名路径指向 compat-geox-adobe-rules 和 compat-geox-docker-rules。需要六个精确功能域时选核心 ID。不要重定向短链。五端核 canonical 与各自原版，异 ID 的缺口由 tests/check.py 固化。tests/standalone.json 验证购物不吃 AWS，s3.amazonaws.com 归 AWS，aws.amazon.com 只裁定排除购物，不新增归属。ABC/CBS News 排除两个流媒体组；国内新闻继续沿用既有双向反例。

## C · S05 E02 I01（每次变更，DOT 与专家）

Surge combined/ad-reject.list 固定原版。首扫四个静态交叉按域、规则、原路由记录在测试，非业务放行；HTTPDNS 影响待实机。保护表优先，新增交叉必须逐项取证，禁止泛化豁免。扫描域名、后缀、关键词及近似通配，IP、URL-REGEX 与真机内核另核。adspace 匹配 deadspacegame.com 不证明归属或故障，Loon 无该路径。若日志证明正常业务误伤，单独评估精确前置保护及反向广告样本，禁止改原锁。

## E · E04 R03（完整 Verify，DOT）

review 工件 rule-diff.json.clients 按路径给旧新 ID、canonical、哈希、计数、增删行、退役、两版来源与 provenance 摘要。非客户端变化另列。行数忽略注释、空行和 YAML 头，不代表语义等价；同数量替换仍有增删，排序变化看哈希。下游按实际路径交集筛订阅，拒绝基线错配，alias 与 canonical 不重复统计业务量。未发布公共附件，恢复、全量核验和发布门禁不变。

## F · C01 C03 E01 E06（每周复用覆盖日，隔周汇总）

七项均来自26.7小时转述，原始日志缺失，全部待证，不纳入拒绝规则。仅为待检假设：
- log0-misc-lf.amemv.com、polaris5-normal-zb.zijieapi.com：核主体、播放、登录、消息与重试。
- mssdk3-normal-hj.zijieapi.com、mum.alibabachengdun.com：优先核安全验证、登录、支付风控，未证前保留。
- t2.xiaohongshu.com：核图片、笔记、搜索及上传。
- api-access.pangolin-sdk-toutiao1.com：核 SDK 初始化、内容加载及正常奖励链。
- ca.iadsdk.apple.com：核 Apple 官方说明、商店、账户及内容反例。

专家仅交脱敏时间窗、应用版本、主机、命中策略、响应类别、正常功能对照和恢复证据摘要；不交账号、令牌、原日志。DOT 核第一方归属、共享边界、重复率与功能因果。需真机由 CGC 指定窗口后 Cherry 分端复验，Loon 0/9暂停。证实通用影响才建独立草稿，禁止按频次自动 REJECT-DROP。
