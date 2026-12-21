# Theme_Project

Claude / Anthropic 暖纸风格主题的统一仓库（Obsidian / T3 Code / Firefox / Antigravity / Claude Desktop / Stylus legacy）。

## 目录结构

| 目录 | 内容 | 实际安装位置 |
| --- | --- | --- |
| `obsidian/` | Claude Obsidian 主题（`manifest.json`、`theme.css`，v3.4.0） | `Learning/.obsidian/themes/Claude` → `Project/Original/Theme_Project/obsidian` |
| `t3code/` | T3 Code 主题 JSON（`claude.json` 为 Claude · 暖纸；`ink-jade.json` 为墨玉）。暖纸的自定义 CSS 源码在 `src/claude.css`，用 `./build.py` 原地写回 JSON | `~/.t3/userdata/themes/*.json` 与仓库文件为**硬链接**（T3 扫描目录不识别符号链接） |
| `firefox/` | Firefox 主题（`userChrome.css` 浏览器界面；`userContent.css` 阅读模式） | 当前 Firefox profile 的 `chrome/` 下两个符号链接 |
| `antigravity/` | Google Antigravity 桌面端主题（`theme.css` + `install.sh` / `patch_app.py` 注入补丁） | `~/.config/antigravity-claude/theme.css`（由 `install.sh` 同步）；`~/.local/bin/antigravity` 启动器执行 `~/.local/opt/antigravity-claude/Antigravity` 修补副本 |
| `claude-desktop/` | Claude Desktop 桌面端主题（`theme.css` + `install.sh` / `patch_app.py` 注入补丁） | `~/.config/claude-desktop-claude/theme.css`；`~/.local/bin/claude-desktop` 启动器指向修补副本 `~/.local/opt/claude-desktop-claude/claude-desktop` |
| `chatgpt-desktop/` | ChatGPT Desktop 桌面端主题（`theme.css` + `install.sh` / `patch_app.py` 注入补丁；额外指定 Literata / 霞鹜文楷 / Maple Mono 字族） | `~/.config/chatgpt-desktop-claude/theme.css`；`~/.local/bin/chatgpt` 指向修补副本 `~/.local/opt/chatgpt-desktop-claude/chatgpt` |
| `stylus/` | Stylus 兼容导出（legacy）：从独立仓库 `../claude-paper-webthemes` 的主题源生成 `.user.css` 与备份 JSON，`install.py` 可自动写入 Stylus | `python3 stylus/install.py`（需退出 Firefox）；手动后备：在 Stylus「管理 → 备份 → 导入」选择 `stylus/claude-paper.stylus-backup.json` |

## 共享设计语言

四个主题共用同一套"纸面"语汇，改动时请保持一致：

| 要素 | 浅色 | 深色 |
| --- | --- | --- |
| 纸面 / 侧栏 / 卡片 | `#FAF7F0` / `#F2EEE4` / `#FFFCF5` | `#1E1B18` / `#181512` / `#26221E` |
| 墨色 / 次级 / 弱化 | `#171512` / `#3D3A34` / `#69645A` | `#F4EFE6` / `#D7D0C4` / `#A69E92` |
| 赤陶强调 / 链接 | `#B85534` / `#A64B2A` | `#D97757` / `#E8A184` |
| 发丝线 / 强发丝线 | `#E4DED1` / `#D3CCBC` | `#38322B` / `#4D453B` |
| 选区 | `rgba(184,85,52,.20)` | `rgba(217,119,87,.27)` |
| 阴影 | 赭褐色调 `rgba(74,52,30,…)`，双层（贴面 + 漫射） | 纯黑双层 |
| 聚焦环 | 强调色边框 + `0 0 0 3px rgba(184,85,52,.16)` | `… rgba(217,119,87,.22)` |

- **纸纹三层（零 `mix-blend-mode`）**：纤维（各向异性噪声）+ 斑驳（低频噪声）+ 暗角，叠加细颗粒；通过 SVG `feColorMatrix` 阈值截断输出纯 Alpha 暖赭褐（浅色）/ 暖米白（深色）纹理，避免全屏 `mix-blend-mode` 触发 Chromium 合成层重绘位移。
- **中性色一律偏暖**：不再使用 `#141413`、`rgba(20,20,19,…)` 之类偏冷的灰，叠加色用墨色 `rgba(23,21,18,…)` / 纸色 `rgba(244,239,230,…)`。
- **统一的排版细节**：引用块 3px 实心赤陶边；行内代码 5px 圆角 + 发丝内描边；`kbd` 为凸起的纸质键帽；`hr` 为两端渐隐的手绘线；滚动条平时为赭褐色、拖动时变赤陶色。

## Git 工作流

- `main`：稳定主线，Obsidian 与 Firefox 的符号链接都指向这里。
- `dev`：在独立工作树 `Project/Original/Theme_Project-dev` 里继续开发；改完测试后合并回 `main`。
- 历史提交由原 `claude-obsidian-theme`、`firefox-claude-theme` 仓库导入保留。

## 说明

- 除 ChatGPT Desktop 主题按本机字体方案显式指定 Literata（拉丁）/ 霞鹜文楷（中文）/ Maple Mono（代码）字族外，所有主题均不覆盖字体、字号与字重；仅修改配色、纹理、边框与部件细节。
- Antigravity 的修补副本在 `/opt` 之外：pacman 更新 Antigravity 后重新执行 `antigravity/install.sh` 即可重建；单独修改 `antigravity/theme.css` 后重跑脚本只同步 CSS。详见 `antigravity/README.md`。
- Claude Desktop 同理：`claude-desktop/install.sh` 把系统包 `/usr/lib/claude-desktop` 复制到 `~/.local/opt/claude-desktop-claude/claude-desktop` 并修补其中 `app.asar`，系统包更新后重跑即可；单独修改 `claude-desktop/theme.css` 后重跑只同步 CSS。详见 `claude-desktop/README.md`。
- ChatGPT Desktop 同理：`chatgpt-desktop/install.sh` 把系统包 `/usr/lib/chatgpt` 复制到 `~/.local/opt/chatgpt-desktop-claude/chatgpt` 并修补其中 `app.asar`，系统包更新后重跑即可；单独修改 `chatgpt-desktop/theme.css` 后重跑只同步 CSS。详见 `chatgpt-desktop/README.md`。
- T3 Code 暖纸主题的 CSS 请改 `t3code/src/claude.css`，再执行 `t3code/build.py`（原地写入，保留硬链接）。
- T3 Code 如果通过 `t3_theme_set` 重新发布主题，可能会把主题文件替换成普通文件从而断开硬链接（`git merge` / `checkout` 改写文件时同理）；重新执行 `ln -f Project/Original/Theme_Project/t3code/<name>.json ~/.t3/userdata/themes/<name>.json` 即可恢复。
- Firefox 的 `user.js` 里已启用 `toolkit.legacyUserProfileCustomizations.stylesheets`，改完需完全退出并重启 Firefox。
- 网页主题、全网字体与 Lumen / Folio 新标签页/主页已拆分到独立仓库：[claude-paper-webthemes](https://github.com/0x0A6K1A2GI/claude-paper-webthemes)（本地 `../claude-paper-webthemes`）。构建与 AMO 签名说明见该仓库 `README.md`。
- `stylus/` 现在只是兼容导出：运行 `python3 stylus/build.py` 会从 `../claude-paper-webthemes`（可用 `CLAUDE_PAPER_EXTENSION_REPO` 覆盖路径）读取主题源生成 Stylus 文件；`python3 stylus/install.py` 仍可在退出 Firefox 后同步到旧 Stylus 安装。

## License

本仓库内容采用 GNU General Public License v3.0 only（GPL-3.0-only）授权，详见 [LICENSE](LICENSE)。
