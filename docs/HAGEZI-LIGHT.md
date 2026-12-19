# HaGeZi Light 独立过滤包（候选）

- 永久 ID：`ads-hagezi-light`。默认不启用，不纳入任何既有聚合包、默认优先级或核心域名所有者索引。
- [上游 HaGeZi Multi LIGHT](https://github.com/hagezi/dns-blocklists)；锁定提交、版本、数据/许可证 SHA-256 见 [lock.json](../sources/bulk/lock.json)。
- 源文件为上游 `wildcard/light-onlydomains.txt` 的逐字节无损 gzip 快照；发布产物包含解压后的完整原文件（保留头部声明）和 GPL-3.0 原文。9 份五端转换产物同属 GPL-3.0，CGC 通用编译器仍为 MIT。转换仅改语法，不增加子域通配，不移除、不新增域名。
- 这个包是基础广告、追踪、遥测及部分恶意域名过滤，不保证不存在误拦；不替代安全防护，不等同其他强度或 IP 名单。启用前测试支付、认证、系统更新和应用服务。若已有过滤包，避免重复启用。
- 核心保护主机碰撞、格式/数量异常、许可变化或下载失败均需复核；不默默删改上游。数据与核心服务的重叠单列，不改变原优先级。在线查找与模拟器读取经固定版本校验的完整名单，无需在移动端渲染九万行。
- AI 由 `ai/catalog.json` 的 bulkMatches 与详情 matchesPath 读取独立名单、用 manifest 校验；不能把核心 `ai/domains.json` 的无匹配当作这个包未命中。
- 已复用每日 Verify；`python build/bulk_watch.py --stage` 可生成隔离候选和增删清单，人工核验后才替换源快照。正式发布前严格核验上游与许可，按现有流程测试、审批及全量读回。保留 Stable/Fixed 路径，失败不更新现用版本。
- 五端转换全量逐项等价测试；iOS 客户端真机兼容性仍待验，尤其是大名单的内存和刷新时间。
