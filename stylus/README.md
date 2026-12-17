# Claude · 暖纸 — Stylus 网页主题

把 `Theme_Project` 的暖纸配色与纸纹搬到 Stylus，用于普通网页。色板与 SVG 纸纹直接从 `../firefox/userContent.css` 提取，保证和 Obsidian / T3 Code / Firefox 阅读模式一致。

## 文件

| 文件 | 作用域 | 说明 |
| --- | --- | --- |
| `claude-paper-global.user.css` | 所有 `http(s)` 站点（排除下面三个域名） | 暖纸底色、墨色文字、纸纹、选区、原生链接 / 滚动条 / 焦点环；轻量、不破坏复杂组件 |
| `claude-paper-wikipedia.user.css` | `wikipedia.org` 及子域 | 覆盖 MediaWiki Codex 色板变量、页面表面、链接、代码、表格、弹窗 |
| `claude-paper-github.user.css` | `github.com` 及子域 | 覆盖 Primer 明暗色板、按钮/控件、Markdown、代码、贡献图 |
| `claude-paper-bilibili.user.css` | `bilibili.com` 及子域 | 覆盖灰阶/品牌/状态色板与语义变量，适配首页顶栏、搜索框与基础表面 |

`src/*.css` 是模板与手写规则；`build.py` 把 `firefox/userContent.css` 里的 `--claude-*` 变量注入模板并生成上面的 `.user.css`。**不要直接改生成的 `.user.css`**，改 `src/` 或 `../firefox/userContent.css` 后重新生成：

```bash
python3 stylus/build.py
python3 stylus/build.py --check   # 只检查是否过期
```

## 安装到 Stylus

1. 确认 Firefox 已安装 Stylus 扩展。
2. 在 Stylus 扩展菜单里打开「管理样式」→「写新样式」。
3. 打开对应的 `.user.css`，全选复制，粘贴替换编辑器全部内容。
4. 保存并在 Stylus 弹窗中启用。建议四份都启用：全局样式已用 `regexp` 排除 Wikipedia / GitHub / Bilibili，不会和站点样式叠加纸纹。

## 明暗模式

- 全局样式、站点样式默认跟随系统 `prefers-color-scheme`。
- Wikipedia 同时识别站内主题类：`skin-theme-clientpref-day` / `night` / `os`（手动切换「外观」也能生效）。
- GitHub 识别 `data-color-mode="light|dark|auto"`；Bilibili 识别 `html.bili_light` / `html.bili_dark`，没有类时跟随系统。
- 纸纹强度由 `--claude-grain-opacity` 控制；不想要纸纹时删掉对应样式里的 `html::before` / `html::after` 两块即可。

## 已知边界

- 只改颜色、边框、纹理与基础部件，**不改字体与字号**。
- 全局样式刻意保守：不会强行覆盖复杂站点的按钮、卡片与内联样式；遇到适配不完整的站点，可以再加一份站点样式。
- 站点改版后选择器可能失效；`wikipedia` / `github` 主要依赖官方 CSS 变量，通常比直接改 DOM 类名更耐改版；`bilibili` 变量体系改动最频繁，可能需要按实际页面补规则。
- 需要 Firefox 113+（站点样式使用标准 `color-mix()` 做色阶混合）。
