# CloudWiki 深色兼容候选（未部署）

2026-12-03：目标站公开返回的默认皮肤为 Citizen（HTML 标示 3.22/3.24），主题类为 `skin-theme-clientpref-os`，可用系统偏好测试。公开查询 `?useskin=vector-2022` 返回了真正的 Vector 2022 皮肤，但当前 HTML 标为 `vector-feature-night-mode-disabled`、`skin-theme-clientpref-day`；Appearance 出现不等于开启夜间可选项。Minerva 页面可用，未确认目标实例允许其打开颜色选项。推荐先保留已可用的 Citizen 原生主题；若运营者希望切到 Vector 2022，应先在平台允许的设置中启用 Vector 的 night mode，并核对匿名/手机入口（不假设本地管理员有农场配置权限），再考虑默认皮肤切换。不要用 Common.css 伪造全站皮肤或强迫深色。

部署候选 `oreki-wiki-skin.css` 仅作用于 `.mw-parser-output .oreki-wiki`（需支持编辑站点样式的管理员审阅后写入 MediaWiki:Common.css）。请先导出既有 CSS 版本和修订号，追加候选，不覆盖其他贡献；验收前先在指定试验内容加 wrapper，回滚时撤销该一段和 wrapper，不动皮肤和已有页面正文。TemplateStyles 是否启用、及其对该 CSS 语法的净化尚未验证，不直接将候选写入 TemplateStyles。通常正文和普通链接继续交给原生皮肤；卡片、提示框、宽表和备用公式按 Wikimedia 主题令牌适配，旧皮肤有显式色值。改版不引入 JS、外部资源、闪屏脚本、全局反色或强制字号。

迁移标记：`<div class="oreki-wiki">` 包裹迁移内容；可滚动宽表采用 `<div class="oreki-table-scroll" role="region" aria-label="具体表名，可横向滚动" tabindex="0">`，并保留 table/caption 与表头；展示公式块使用 `.oreki-math-display`，若 CloudWiki 已启用 Math 则优先原生渲染，否则仅对精确等价内容使用 HTML 上标/下标或保留可回读原式；`.oreki-figure` 令图片响应式，只有明确确认是深色笔画、透明背景的图才加 `.oreki-figure-light`，用受限浅色底保留图色，不触及截图和普通图片。

离线 `fixture.html`、`verify.cjs`、`verify.log` 和两张截图验证不依赖网上入口。测试包括自动深/浅、手动浅覆盖系统深、手动深覆盖系统浅、Citizen 黑色主题类、手机 360/390/412 和桌面 1280：内容无全页横溢，宽表可局部滚动且可聚焦，正文/链接/红链/公式在默认回退配色均 ≥4.5:1，图原色不反相。visited 颜色按媒体维基令牌和回退定义，浏览器隐私机制不读取真实访问历史来验证。目标站仍待实际样式安装后抽查：已安装 skin token 的实测对比、站点壳层、数学和历史 SVG、手机触控及更复杂表格。试验临时账号已封，未部署、未申请豁免、未更换账号。

官方说明：
- https://www.mediawiki.org/wiki/Recommendations_for_night_mode_compatibility_on_Wikimedia_wikis
- https://www.mediawiki.org/wiki/Manual:Client_preferences
- https://www.mediawiki.org/wiki/Skin:Citizen
