# CloudWiki · 原站页面与文件迁移清单

这是本地准备工件，不会创建 MediaWiki 页面、修改 Git 或切换域名。来源为 AD-Oreki-Wiki Git 快照，`pages.json` 记录完整提交及逐文件 SHA-256。公开索引下载只保存路径键，不保存网页正文。所有生成步骤只读 Git 对象，不读取脏工作树文件。

- `pages.json`：140 篇源 Markdown 的目标页面标题与来源；60 篇原版译文保留固定修订和许可；11 个原站公开图像逐项标注出处状态，不能把文字许可自动套给视觉素材。
- `legacy-map.json` / `old-to-new.csv`：314 个去重的规范或兼容 URL；部署时保留原有路径参数/锚点，并在切换前逐步验证。92 个 Quartz 自动标签地址另列，拟映射到 MediaWiki 分类，而不是伪造 92 篇条目。根 `/tags` 需单独设导航处理方案。
- `asset-provenance.json`：Git 变动记录和 SVG 是否含嵌入图片、脚本、外链；两份 Logo 的项目制作说明已核实，精确发布条款仍需确认；没有擅自重新授权素材。
- `public-index.json`：当前旧站公开 Quartz 索引键，以便完全离线复现。
- `verification.log`：索引覆盖、命名/URL 查重、源哈希与输出逐字节复现验收。

使用 Python 3 与 PyYAML：

```sh
./generate-map.py --repo ~/AD-Oreki-Edition/Wiki --published-index ./public-index.json
./verify-map.py --repo ~/AD-Oreki-Edition/Wiki
```

后续更新时先审定新的源 commit 和发布索引，保留既有去向，不自动覆盖目标站上的贡献者编辑。Markdown 转换、目标站移动端渲染、公式扩展、原版命名空间正式设置、图片许可与获准上传尚需独立验收。现有旧站保留不动。

## 旧站跳转离线演练

`./generate-redirects.py` 生成 `redirect-staging.json`；`node redirect-resolver.test.mjs` 验证 314 个确切地址的 MediaWiki URL、目录别名、未知地址、92 个尚未验证的标签地址以及链接参数保护。这些是离线工件，不是 GitHub Pages 部署文件；无默认跳首页或通配规则。查询仅转移普通 UTM 流量标记，主动丢弃 MediaWiki 控制参数（例如 `action`、`title`、`oldid`、`diff`）。旧链接锚点由浏览器读取并原样传递，但不能仅凭保留字符串宣称标题锚点兼容；上线前应对 Quartz 和 MediaWiki 的章标题逐一核对。需要验证目标实际存在、没有改写其他维护者资料后，才允许启用旧站跳转。
