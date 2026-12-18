# 发布与回退

首版基线

- 数据构建提交 `9c3241e8fd50ba63f4db0ce9489a3b6d03309124`
- 产物提交 `e2d7c0ff05f378b4ba15060b03072479fab1cfb6`
- 发布树 `f05912d5952b99aea13fdb3e2025fc7a6728af1a`
- manifest.json SHA-256 为 `d62abdb9063274cfbf66915b8d6da0a11cd483b60ea4ecfae11ffa4951f0488f`

[Stable](https://raw.githubusercontent.com/CGC0526/CGC-Rules/stable/manifest.json) 取 stable 分支。[Fixed](https://raw.githubusercontent.com/CGC0526/CGC-Rules/e2d7c0ff05f378b4ba15060b03072479fab1cfb6/manifest.json) 取产物提交，后接清单相对路径。不得将开发分支用作订阅。分支切换是原子操作，CDN、DNS 和客户端缓存刷新不同步。强一致部署必须把同一 SHA 写入所有地址。

1. 只从已审查的 main 发布。更新 VERSION，核查变更原因、新增和退出服务、上游与保护用例。工作区干净，保留历史分支。运行 MAINTENANCE.md 的离线命令。首版经 GitHub Git 数据接口上传完整树并核对 tree SHA，在独立 CI 和另一台执行环境回读，才保留 verified-1.0.0 和 stable。
2. 后续由所有者在 Actions 中手动启动 Promote reviewed release。对变化的上游阻止直接提升。release.sh 用隔离索引创建仅含 dist 内容的候选树，旧链接不得缺失，规则内容未变不得发版。候选公开回读通过后打版本标签，再快进 stable。失败不覆盖旧标签，纠错用新候选号。首次发布单独登记 GitHub Release。
3. 重新 clone 已发布分支到独立目录，在源项目执行 `python build/verify.py stable /path/to/clone` 与 `python build/verify.py SHA /path/to/clone`。SHA 应等于信任的产物提交。对镜像可传第三个参数为基础 URL，按同一相对路径校验。未配置默认镜像。
4. 生成目录前以已验收 manifest 为准，运行 `python build/index.py 产物完整SHA`。更新 docs 与网站缓存。站点读取 stable 清单和固定提交，在网络异常时回退到带校验值的本地快照。首版网站使用 web/index.html 与固定版 manifest.json 重命名的 fallback.json。
5. 回滚先核对历史提交与清单、对比现有路径。不得丢失后来新增的正式链接。若路径集合一致，在干净的发布克隆内执行下列命令，变量 GOOD 为已验收产物 SHA。用新提交恢复旧树，不改写历史。切换前先核对 candidate 和旧清单，切换后再次执行 verify。若路径不同，须另建保留全部入口的回退版本。

```sh
git fetch origin stable
tree=$(git rev-parse "$GOOD^{tree}")
next=$(git commit-tree "$tree" -p origin/stable -m "Restore $GOOD")
git push origin "$next:refs/heads/rollback-$next"
# 在源码目录用已核对的历史克隆回读 next，全部通过后再执行下一行
git push origin "$next:refs/heads/stable"
```
