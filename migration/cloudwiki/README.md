# CloudWiki 迁移工作区

这里是旧 Wiki 源码转换、只读备份与候选样式，不是上线文件。不接入 GitHub Pages 部署，不创建 CloudWiki 页面，也不启用任何双向同步。内容基线 12b707fc；线上 CloudWiki 是切换后的唯一编辑源，GitHub 保存可审计的备份和恢复历史。

1. map/ 检查实际公开路径，逐页保留来源和许可。机器生成的标签路由待匹配原生分类；三份未公开草稿不迁。
2. converter/ 把 Markdown 转成 MediaWiki 源码。默认在旧图未核实转载权限前只链接原图；Math 未启用时保留可复制公式文本。元数据和标记须作为逐页人工审阅入口，不把格式转换当作编辑审校。
3. sync/ 只做目标快照、增量只读备份、审批列表和写入计划。默认审批列表为空，已有页面（含首页）不覆盖。CloudWiki 站方认可后才另行分批导入。不要把账号凭据写入仓库。
4. dark/ 是基于原生皮肤、限定内容范围的样式候选，先看移动和桌面深浅两种主题。没有对实际目标站应用站点 CSS。
5. 先备份目标现有页面及旧 Pages 构建，再试迁、回读和验收。全部通过后再单独评审兼容重定向和历史回滚。当前没有生产切换。

合并与发布仍受现有 Wiki PR、独立审查、链接、样式及两端验收规范约束。

## 本地复验

从仓库根以隔离 Python 环境安装 converter/requirements.txt。使用 converter/convert.py --help 选择固定的 Git 根、映射文件、输出目录和公式模式，不要覆盖手工审校过的成品。生成至 converter/batch-output 后，在 converter/ 运行 python3 -B test_convert.py。生成源码不进入旧站公开 content/ 目录。同步测试使用 python3 -B sync/test_wiki_sync.py；重定向测试使用 node --test map/redirect-resolver.test.mjs；样式验收命令见 dark/README.md。

预备快照只含目标站当时公开的三个页面及其修订号，未备份账号数据；不代表上线后完整备份。
