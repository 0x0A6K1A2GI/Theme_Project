# Claude · 暖纸 — Stylus 兼容导出（legacy）

> 网页主题的**主项目**已迁到独立仓库 [`claude-paper-webthemes`](https://github.com/0x0A6K1A2GI/claude-paper-webthemes)（本地 `../claude-paper-webthemes`）的 Firefox WebExtension；本目录仅保留从同一份主题源导出 Stylus `.user.css` / 备份 JSON 的兼容构建，以及可选的 Stylus 自动写入脚本。

## 文件

| 文件 | 作用域 | 说明 |
| --- | --- | --- |
| `claude-paper-global.user.css` | 所有 `http(s)` 站点（排除下面四个站点） | 暖纸底色、墨色文字、纸纹、选区、原生链接 / 滚动条 / 焦点环；轻量、不破坏复杂组件 |
| `claude-paper-wikipedia.user.css` | `wikipedia.org` 及子域 | 覆盖 MediaWiki Codex 色板变量、页面表面、链接、代码、表格、弹窗 |
| `claude-paper-github.user.css` | `github.com` 及子域 | 覆盖 Primer 明暗色板、按钮/控件、Markdown、代码、贡献图 |
| `claude-paper-bilibili.user.css` | `bilibili.com` 及子域 | 覆盖灰阶/品牌/状态色板与语义变量，适配首页顶栏、搜索框与基础表面 |
| `claude-paper-google.user.css` | 裸域/`www.google.*` 搜索页 | 覆盖 Google 搜索色板与 Material 3 变量，适配搜索框、结果链接/摘要、标签栏、页脚与弹窗 |
| `claude-paper-fonts.user.css` | 所有 `http(s)` / `file` 页面 | 统一全网字体：英文/拉丁用 Literata，中文用 LXGW WenKai，代码与等宽区域用 Maple Mono NF CN |
| `claude-paper.stylus-backup.json` | — | Stylus 备份格式，包含上面 6 份样式，可一键导入/覆盖同名样式 |
| `install.py` | — | 自动更新脚本：直接写入 Firefox 的 Stylus IndexedDB，更新/新增同名主题样式并保留其他样式 |

主题 CSS 的唯一源码在独立仓库 `../claude-paper-webthemes/themes/*.css` 与 `themes.json`；`build.py` 复用该仓库的 `build.py` + `palette.css` 提取 `--claude-*` 变量并生成上面的 `.user.css` 与备份 JSON（仓库路径可用 `CLAUDE_PAPER_EXTENSION_REPO` 覆盖）。**不要直接改生成的 `.user.css`**；改独立仓库的主题源后重新生成：

```bash
python3 stylus/build.py
python3 stylus/build.py --check   # 只检查是否过期
```

## 自动安装 / 更新（推荐）

需要**完全退出 Firefox**（脚本通过 profile 的 `lock` 检测，运行中会拒绝写入；`--wait 60` 可等它退出）。在仓库根目录运行：

```bash
python3 stylus/install.py
```

脚本会：

1. 自动运行 `build.py` 重新生成 6 份 `.user.css` 和备份 JSON；
2. 自动找到当前 Firefox profile 里的 Stylus `stylish` IndexedDB 数据库；
3. 用临时 headless Firefox 把样式对象序列化成 Firefox 原生 IndexedDB 记录，再写入真实数据库；
4. 按样式名替换原有的 `Claude · 暖纸 — *`，新增缺失的（例如首次安装 Google 样式），**保留你在 Stylus 里的其他样式**；
5. 修改前自动备份数据库到 `~/.cache/claude-paper-stylus/backup-<时间>/`，写后做存在性校验。

常用参数：

- `--wait 60`：如果 Firefox 还开着，最多等 60 秒直到退出
- `--profile PATH`：有多个 profile / 自动识别不对时手动指定
- `--firefox PATH`：指定 firefox 可执行文件
- `--dry-run`：只打印将要更新的样式，不改数据库
- `--no-build`：跳过自动运行 `build.py`

更新完成后重新打开 Firefox（或在已打开的情况下直接刷新页面；Stylus 在下次启动时读取新数据库）。

## 手动安装到 Stylus（后备）

### 方式一：导入备份 JSON

1. 打开 Stylus「管理样式」页面。
2. 点左侧/顶部的「备份」区域里的「导入」，选择 `claude-paper.stylus-backup.json`。
3. 导入报告里会列出 6 份新增/更新；如果之前装过同名样式，会直接覆盖修正。

### 方式二：逐份粘贴生成的 `.user.css`

1. 确认 Firefox 已安装 Stylus 扩展。
2. 在 Stylus 扩展菜单里打开「管理样式」→「写新样式」。
3. 打开 `stylus/` 根目录下的 `claude-paper-*.user.css`，全选复制，粘贴替换编辑器全部内容。
4. 保存并在 Stylus 弹窗中启用。建议全部启用：全局样式已用 `regexp` 排除 Wikipedia / GitHub / Bilibili / Google，不会和站点样式叠加纸纹。

如果不小心把未注入令牌的模板粘贴进了 Stylus，页面会因为 `--claude-*` 变量未定义而背景透明、颜色错乱；用上面的备份 JSON 重新导入即可覆盖修正。

## 明暗模式

- 全局样式、站点样式默认跟随系统 `prefers-color-scheme`。
- Google 搜索样式按 `www.google.*` / `google.*` 裸域匹配，不接管 Gmail、Drive、Docs 等子域；若你常用 `mail.google.com` 之类的子域，不会被它影响；明暗跟随系统。
- 全网字体的匹配顺序是 `Literata → Claude LXGW（LXGW WenKai Medium）→ LXGW WenKai → emoji → sans-serif`（拉丁字形由 Literata 提供，中文固定命中本机最高字重 LXGW WenKai Medium 500；标题等 600+ 字重会由浏览器在 Medium 上再加粗）；代码/等宽块为 `Maple Mono NF CN`。为不破坏图标，带 `icon` / `fa-` / `material-icons` 等类名的元素以及 KaTeX/MathJax 和代码编辑器不参与强制替换；如需单独关闭或测试，只启用/停用 `claude-paper-fonts.user.css` 即可。
- 字体展示/下载站（`fonts.google.com`、`fonts.adobe.com`、MyFonts、Font Squirrel、Fonts In Use、DaFont、FontSpace、Fontke 等）已在 `fonts.css` 的 `regexp` 里排除，不套用强制字体；遇到其他字体站可在 Stylus 弹窗里对当前站点关掉该样式，或把域名加进该排除列表后重跑 `build.py`。
- Wikipedia 同时识别站内主题类：`skin-theme-clientpref-day` / `night` / `os`（手动切换「外观」也能生效）。
- GitHub 识别 `data-color-mode="light|dark|auto"`；Bilibili 识别 `html.bili_light` / `html.bili_dark`，没有类时跟随系统。
- 纸纹强度由 `--claude-grain-opacity` 控制；不想要纸纹时删掉对应样式里的 `html::before` / `html::after` 两块即可。

## 已知边界

- 只改颜色、边框、纹理与基础部件，**不改字体与字号**。
- 全局样式刻意保守：不会强行覆盖复杂站点的按钮、卡片与内联样式；遇到适配不完整的站点，可以再加一份站点样式。
- 站点改版后选择器可能失效；`wikipedia` / `github` 主要依赖官方 CSS 变量，通常比直接改 DOM 类名更耐改版；`bilibili` 变量体系改动最频繁，可能需要按实际页面补规则。
- 需要 Firefox 113+（站点样式使用标准 `color-mix()` 做色阶混合）。
