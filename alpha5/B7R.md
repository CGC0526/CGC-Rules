# Alpha 3 · B7R-01 地区独立精确补强（仅开发）
 
B7R 独立验收：108 项历史海外对照缺口分为 36 项合理排除/混合区域、36 项候选（41 个待审精确主机）、7 项其他地区、29 项未知。上述历史差额不自动进入规则。单独审核新确认的 12 个 DOMAIN 精确主机（CERN 4、Snapcraft 6、乐视 1、Bandcamp 1）；同时进入其原独立服务、已有聚合和相应的独立地区规则。不能扩大到 DOMAIN-SUFFIX、共享平台或整顶级域，也不表示实际连接的物理位置。业务/真机状态未验证。
 
地区补强单列 overrides/region-exact-additions.json，逐条关联原独立服务和官方事实证据。build/region_supplements.py 拒绝重复、现存命中、共享命名空间、歧义归属及缺少证据的选择器。原 V2Fly 和 dnsmasq 固定快照、许可与来源锁不变；新增登记随 manifest 注册并与地区元数据关联。事实独立摘取、仓库 MIT；不重新分发官方网页或第三方规则清单。撤回须删除对应补充登记，并分别审核是否撤回对应服务的独立添加；重编验证，不改变上游锁。
 
本地实际隔离编译调用原 region_fallback.load/add 和 coverage_map.report，12项地区新增对应18份规范订阅摘要与B7R一致，五端原始地区门槛均通过（大陆3/4、海外108/118）。全源码编译和完整原始测试仍待独立干净 checkout 验收；不能以模拟或隔离编译替代。运行 python tests/check.py 及 python tests/test_region_supplements.py；保留原有测试与阈值。开发状态不得作为生产发布依据，不改 main/stable/Fixed、不退役链接。
