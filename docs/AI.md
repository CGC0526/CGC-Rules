# 面向 AI 和自动化检索的规则集目录

本项目只提供中立的外部规则集。不创建、读取或修改用户私人配置，不提供节点、机场订阅、DNS、凭据或策略。AI 生成链接清单时不要推断用户的策略选择。

地区集 `scope=regional-fallback`：`mainland-regional` / `overseas-regional` 为可独立订阅的域名型地区覆盖；`mainland-fallback` / `overseas-fallback` 是配合专项使用的补集。同一地区选一种（`bulk.exclusiveWith`），不能重复加入。 `matchesPath` 为 DOMAIN / DOMAIN-SUFFIX 行，`rowProvenancePath` 提供来源。默认关闭，不参与普通服务反查或自动合并；明确业务规则先于地区规则，策略由使用者选。

## 选型契约

每个 ids 项及详情中的 selection 都提供 purpose、variant、supported、recommended、exclusiveWith、stage、priority、before、syntax 和 ruleTypes。按客户端和语法展示各候选的区别。standalone 为正式独立使用范围，不是业务实测结论。optionalDerivative 为真的补充版仅用于已经加载相应专项的组合，禁止作为默认替换。先明确专项，再选地区兜底，同地区互斥。反查值为单 ID 或多归属 ID 数组。历史目录缺少这些字段时回读详情并明确缺项，不推测。

## 入口

正式发布含 AI 目录后，使用 `https://raw.githubusercontent.com/CGC0526/CGC-Rules/stable/ai/catalog.json`。若已发布的 manifest 没有此文件，使用现有 `manifest.json`、`provenance.json` 与正式 CSV；不能把开发分支当订阅。目录由与订阅同一构建生成，摘要存在正式 manifest，不接受独立版本或手工覆盖。

1. 从 GitHub stable 分支取得完整**产物提交**，读取该提交的 manifest，验证其与 Stable 当前清单摘要一致。使用 manifest 中的 SHA-256 核对 AI 目录及详情文件。Fixed 是产物提交而非 manifest.source（源码提交）。也可从已核实的 Release 或检索网站 release.json 得到产物提交。
2. 先读 `ai/catalog.json`：包含永久 ID、别名、归类、规则数、专项提醒、详情路径。只有调用方明确指定永久 ID 时才直接定位，普通名称即使与一个 ID 相同也要查全部候选，别名索引使用 NFKC + casefold + trim；多义别名保留所有 ID，根据用途进一步核对，不任意选第一项。
3. 按详情路径读取单个字母分片，核对角色、来源（sourceReferences 是可直接核对的第一方地址或锁定上游文件）、范围、业务与设备状态、组成员、关系、优先级（overlapDetails 提供完整交叉匹配）、精确/后缀及 IP 匹配、可用格式。只需域名反查时读 `ai/domains.json`，精确主机匹配与后缀标签边界匹配分开，返回所有匹配所有者；优先级见详情。IP 只按网段覆盖比较。
4. 选目标客户端的 `recommended` 格式或一个明确的替代格式，实际路径从 `formats` 取得，不猜文件名。Surge 纯域名为 domain（DOMAIN-SET），带 IP 时为 combined（RULE-SET）；Loon、Shadowrocket 为 combined；Stash、mihomo 为 classical。YAML domain/ipcidr 分拆只在显式要求且类型存在时采用。
5. `rawBase + ref + '/' + path` 形成 URL。跟随正式版本使用 stable；同一批精确复现使用第1步产物 SHA。先核验路径及返回类型/字节摘要。旧 Fixed 永远不改。不要输出源码分支地址。
6. 同一种策略才用聚合包替代成员；不要同时重复引用组和其成员，若用户要求不同策略则各选单项。单项按 priority 小到大排列，before 表明必须先于父规则；组重叠时先明确策略范围，不机械排序。related 仅提示关系，不自动追加认证、CDN 等。requiresReview 标记的专项、共享身份认证、共享基础设施、金融与策略敏感项及其聚合均不可默认加入。读取 reviewReasons 和 classification，综合用户明确需求后选择；coverageBoundary 区分单精确主机、单后缀、多条及组合，不能把静态匹配等同业务完整。来源证据不等同完整业务覆盖，device=unverified 不得声称真机通过。

## 调用样例（仅链接，不包含配置或策略）

- 医学影像、Surge：从目录取 ID medical-imaging；若详情推荐 domain 则返回该条明确路径的 Stable 或 Fixed。只需 RSNA 或 Radiopaedia 时选择各自独立 ID，不重复叠加医学影像包。
- Google 与翻译：分别定位 google、translate。若使用两个集合，依据 before 和 priority 让 translate 在 google 之前；不能假定双方策略相同。
- 输入 translate.google.com：在 domains.json 检查精确命中和所有祖先后缀，确认服务与父项关系；不是通过字符串包含或相似名称猜测。

所有输出应注明当前已核实的 releaseVersion、客户端、ID、格式、Stable 或 Fixed、证据边界。遇到共享云、认证、广告或跟踪服务时，保留准确范围，避免无依据扩大匹配。

聚合名称按用途区分：ai 是原人工智能精选组合，ai-tools 为扩展 AI 工具及平台；medicine 为医学健康与临床，medical-imaging 为专门医学影像与放射学。永久 ID、旧订阅路径不变。

优先按 primaryCategory 查找机器目录（所有单项都有分类，不必进入组合才可检索）。roleEvidence 明确区分人工角色与由聚合分类推导的通用标签，不自动推断服务依赖。检索站同步正式产物后提供同 SHA 的 AI 目录备用文件；备用元数据不是订阅镜像，链接仍按正式 Stable/Fixed 生成。

大型独立过滤包（如 ads-hagezi-light）不占用普通服务的域名所有权：若目录存在 refResolution.bulkMatches，按对应 matchesPath 从同一已验证产物读取完整原始名单，校验 manifest 哈希，按详情 scope 判断：exact 为域名精确匹配，native-ip-asn 必须保留 ASN、DNS 选项及原始顺序，不能静态推断完整匹配。此类包始终需要明确启用，不自动追加到任何服务或组合。
