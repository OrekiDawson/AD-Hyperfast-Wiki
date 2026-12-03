# CloudWiki 正式迁移：只读备份、写入清单与回读

此目录没有上线脚本。程序唯一远端动作是 GET 固定站点的 MediaWiki Query API，**不读取 Cookie、Token 或环境中的账号密码**。临时账号被平台封禁后，不换号、不换线路、不修改文本试探过滤器，也不向外部管理员发送未经授权的请求。线上流程需由站方允许的账号或导入流程单独执行。

## 可重复执行命令

```sh
python3 -B test_wiki_sync.py
# 读出当前允许公开访问的页面和附件元数据；采用新文件名保存增量快照
python3 -B wiki_sync.py inventory --output cloudwiki-inventory-<时间>.json
python3 -B wiki_sync.py snapshot --mapping cloudwiki-inventory-<时间>.json \
  --output cloudwiki-backup-<时间>.json --resume
# 只在新的本地目录复演恢复，校验正文哈希并写回可恢复源码
python3 -B wiki_sync.py extract-backup --snapshot cloudwiki-initial-backup.json --output-dir restore-check-<时间>
# 按逐页迁移映射读取目标现状；同一个 --resume 输出只用于真正中断，不能用于刷新
python3 -B wiki_sync.py snapshot --mapping ../map/pages.json \
  --output target-baseline.json --resume
# 编译本地计划，不发编辑/导入请求
python3 -B wiki_sync.py plan --mapping ../map/pages.json --wanted wanted.json \
  --live target-baseline.json --output plan.json
# 经过管理员认可的操作后，重新创建新的 snapshot 比对，不可复用旧快照
python3 -B wiki_sync.py snapshot --mapping ../map/pages.json --output target-after.json
python3 -B wiki_sync.py verify --plan plan.json --fresh target-after.json \
  --output readback.json
```

`wanted.json` 接受 `{"source_sha":"与 pages.json 完全一致","pages":{"原生目标页面标题":"已审阅 wikitext"}}`。不包含未批准内容。自带的哈希是对原始 UTF-8 wikitext 计算，任何差异均进入人工核对，绝不认为格式差异可以直接覆盖。也保存 MediaWiki 提供的版本号、父版本号、时间、内容模型、服务器哈希、保护字段及原始正文；程序仅检查当前可读最新版，不是数据库或全历史备份。

默认每批 10 个标题，每批后停顿；使用 maxlag，遇限流或 503 有界退避，不因失败改账号。快照以原子写入记录游标，恢复只读剩余批次；映射、来源 SHA、站点或游标不一致就拒绝续跑。站点可能在多批次读取中发生编辑，因此上线前必须再取新快照；时间窗里的并发编辑不承诺全站原子一致。

## 保护其他贡献者

- 原生主命名空间、项目、文件、自定义界面、模板、分类、模块已列入公共盘点。讨论/用户空间和不可读页面不复制，未入白名单的自定义命名空间需要逐项确认。
- 缺失页只列为 `CREATE_ONLY_REVIEW_REQUIRED`，未来经获准的发布器须刷新权利和标题，使用 MediaWiki `createonly`，并保存成功后的 revision 与正文哈希。程序不会为已有页面生成更新请求，包括正式首页。
- 现有页源文本相同就跳过。其他编辑、未知/不可读历史、大小写或规范化冲突全部保留，不用新草稿盖掉贡献者版本。正式首页或旧迁移试验页要单独审阅，后续删除需先备份并核实正确标题和权限。
- 正式切换后 **CloudWiki 为唯一编辑源，GitHub 为一向备份及版本历史**。GitHub 中的修改先作为候选，由授权编辑流程决定是否应用到 CloudWiki；不能将 GitHub 挂上自动双向写入，避免回环和覆写。
- Git 备份建议版本化：快照 JSON + 分页导出源码 + 映射 + 经过许可的附档二进制 SHA-256 清单。先与 Git 历史按页面对应做恢复演练，再配置既有仓库内经审核的定期备份。不要放 Cookie、Token、被屏蔽修订或与迁移无关的私人数据。版本冲突应保留旧版和新版本，不回写云站。
- 当前附件仅盘点站点可读公开元数据（URL、mime、服务端 SHA1、字节数）；没有完成对非零文件库的二进制回读，且旧站素材需要许可与归属核验，获准后再上传并下回校验。同样不假定 Math 已启用、SVG 可上传或导入权存在。

## 切换及回滚

仅在正式页面、链接、手机/桌面渲染、附件及公式全验收后，才用旧网址至新标题的冻结映射生成重定向。保留旧 Pages 构建和 Git 提交，不删除目录、不改 DNS 试错。先验证首页与抽样旧路径、带锚点和尾斜杠、无循环及回滚入口；生产变更单独授权并由可信 CI 部署。回滚应重新部署上一个未修改的原始 Pages 构建，而不是反复修改 DNS 或覆盖 CloudWiki 已有贡献。

批次转换成果可通过 `prepare-wanted --conversion ../converter/batch-output/conversion.json --approvals approvals.json --output wanted.json` 生成输入。批准文件格式 `{"source_sha":"同一提交","approved_sha256_by_title":{"目标页标题":"逐页复核后的 SHA-256"}}`。默认没有批准条目；自动转换成功、预览或 hash 一致，不等同于站方批准，没有标记的正式页面也不默认发布。脚本拒绝带任何未清除复核标记、来源变动、路径越界或 SHA 变动的转换结果。
