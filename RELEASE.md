# 发布与回退

## 5.0.0 正式发布基线

正式源码 `6f4da668b33fabf80a06d08e4ebdaa9541e3e1db`，产物 `597b884959225f61055bf8f49bd924db5e27b8f3`，产物树 `ac6641dc372d5ff82e28530a01268c73e41ac618`。完整回执、清单和公开回读证据见 [正式验收](docs/AUDIT.md)。当前操作权限和未关闭项目见 [交接](HANDOFF.md)。

**5.0 恢复边界：**旧 4.2.0 Fixed 和 verified-4.2.0 保持不变，但直接将 Stable 指回旧产物会丢失 54 个新增订阅地址，禁止执行。已演练的恢复契约只验证规则字节及路径，不是可部署的恢复版本。需另建更高版本（如 5.0.1）的审慎恢复候选，按 [RC 恢复契约](docs/RC-PREFLIGHT.md) 核验 `--verify-forward`、来源、语义、五端和路径连续性，再由所有者独立批准正式推广。

## 首版基线（历史）

- 数据构建提交 `9c3241e8fd50ba63f4db0ce9489a3b6d03309124`
- 产物提交 `e2d7c0ff05f378b4ba15060b03072479fab1cfb6`
- 发布树 `f05912d5952b99aea13fdb3e2025fc7a6728af1a`
- manifest.json SHA-256 为 `d62abdb9063274cfbf66915b8d6da0a11cd483b60ea4ecfae11ffa4951f0488f`

[Stable](https://raw.githubusercontent.com/CGC0526/CGC-Rules/stable/manifest.json) 取 stable 分支。[Fixed](https://raw.githubusercontent.com/CGC0526/CGC-Rules/e2d7c0ff05f378b4ba15060b03072479fab1cfb6/manifest.json) 取产物提交，后接清单相对路径。不得将开发分支用作订阅。分支切换是原子操作，CDN、DNS 和客户端缓存刷新不同步。强一致部署必须把同一 SHA 写入所有地址。

1. 只从已审查的 main 发布。更新 VERSION，核查变更原因、新增和退出服务、上游与保护用例。工作区干净，保留历史分支。运行 MAINTENANCE.md 的离线命令。首版经 GitHub Git 数据接口上传完整树并核对 tree SHA，在独立 CI 和另一台执行环境回读，才保留 verified-1.0.0 和 stable。
2. 后续按 [冻结候选与正式发布](docs/PROMOTION.md) 操作：Verify 先完成只读验证并冻结产物。所有者确认同一候选的来源、运行及回执，再将已验过的同一产物发布；禁止发布阶段重建。
3. 重新 clone 已发布分支到独立目录，在源项目执行 `python build/verify.py stable /path/to/clone` 与 `python build/verify.py SHA /path/to/clone`。SHA 应等于信任的产物提交。对镜像可传第三个参数为基础 URL，按同一相对路径校验。未配置默认镜像。
4. 生成目录前以已验收 manifest 为准，运行 `python build/index.py 产物完整SHA`。更新 docs 与网站缓存。站点读取 stable 清单和固定提交，在网络异常时回退到带校验值的本地快照。首版网站使用 web/index.html 与固定版 manifest.json 重命名的 fallback.json。
5. 回滚先核对历史提交、清单、现行入口与[退役记录](docs/RETIREMENT.md)。不能丢失现行正式链接，也不能悄然恢复已退役入口。先用 `python tests/continuity.py --rollback proposed.json live.json` 对已核验的两个清单运行只读门禁。以下为早期历史示例，只有同时满足现行入口兼容、所有者明确授权及当前正式推广门禁，才可参考其隔离恢复步骤。5.0 不适用直接恢复旧树；不得绕过现行正式推广流程。变量 GOOD 为已验收产物 SHA。用新提交恢复旧树，不改写历史。切换前先核对 candidate 和旧清单，切换后再次执行 verify。若不兼容，须另建保留现行入口及退役记录的恢复候选，并完成同等验收。

```sh
git fetch origin stable
tree=$(git rev-parse "$GOOD^{tree}")
next=$(git commit-tree "$tree" -p origin/stable -m "Restore $GOOD")
git push origin "$next:refs/heads/rollback-$next"
# 在源码目录用已核对的历史克隆回读 next，全部通过后再执行下一行
git push origin "$next:refs/heads/stable"
```

## 2.0 及以后

基准参见 [HANDOFF](HANDOFF.md)。当前发布门槛和失败恢复见 [冻结候选与正式发布](docs/PROMOTION.md)。全量 Verify 先冻结候选；所有者审批后才取得写入权限。Fixed、版本标签、签名和发布目录经核对后，最后切换 Stable。失败只允许续跑同一回执，已存在的同版引用与附件不会覆盖。历史 2.0 的首次发布核验分别保存在 verify-v2 和 check-stable-v2 工作流。

新版站点静态目录可用以下方式从已验收的独立发布克隆生成。最后一个参数是可选 CGC-Icons 公共索引，缺失时使用文本图标。保留站点 ID 与公开访问策略。不得回写图标仓库。

```sh
python web/prepare.py /path/to/verified-tree "$GOOD" /path/to/site/dist /path/to/Apps.json
```

用该版本的正式 manifest 执行 build/index.py 和 build/depth.py，刷新 main 的静态目录及报告。GitHub Release 另附固定批次的 CSV。后续自动发布不能替代对 main 文档和站点备用文件的复核。

3.1 候选新增 AI 目录：`web/prepare.py` 对正式产物的 AI 清单逐文件 SHA-256 回读后才复制备用目录，站点仅在同一产物快照下展示本地镜像。缓存使用 IndexedDB，并保留旧 localStorage 回退读取；元数据获取失败时仍尝试上次完整的校验快照。备用目录只镜像元数据，并不是 12,000+ 订阅文件的第二托管服务；完整订阅镜像须另有可用托管及全量验证。`python tests/site_prepare.py` 校验损坏 AI 分片不会替换旧文件。

## 检索站图标维护

站点图标按永久服务 ID 与 CGC-Icons 当前图标 ID 明确绑定；已核验关联及类别见 profiles/site-icons.json。运行以下命令时同时传入同一 CGC-Icons 提交的 Apps.json 与 IconSet/Qure-Color-Apps/Sources.json（只读），避免同名误配。找不到、退役或不是该业务的图标时回退为标明类别的图标或简称。独立服务的类别图标只作为角标；聚合包使用整体类别图标。关联品牌代表同厂产品，不等同独立服务的官方标志。不要根据名字相似度自动加入新绑定。

```sh
python web/prepare.py /path/to/verified-tree "$GOOD" /path/to/site/dist /path/to/Apps.json /path/to/Sources.json
```

图标维护不改正式规则或生成另一份规则清单。检查已选固定 URL 在现用索引中仍有效，并确认新版 icon-meta.json 与 icons.json 对应相同服务 ID；更新站点仍使用同一正式产物。

## 4.2 来源核验

正式发布和维护统一遵循 [来源门禁](docs/SOURCE-GATE.md)。已锁输入与未来上游候选分离，按上一正式 Stable 对应的源码快照判断范围。仍须完整回归、所有者审批和公开地址验证。

5.0 的候选演练与正式发布证据已分开归档。参见 [RC preflight and compatibility recovery](docs/RC-PREFLIGHT.md)。
