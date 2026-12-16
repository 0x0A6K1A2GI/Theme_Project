# Theme_Project

Claude / Anthropic 暖纸风格主题的统一仓库（Obsidian / T3 Code / Firefox / Antigravity）。

## 目录结构

| 目录 | 内容 | 实际安装位置 |
| --- | --- | --- |
| `obsidian/` | Claude Obsidian 主题（`manifest.json`、`theme.css`，v3.3.2） | `Learning/.obsidian/themes/Claude` → `Project/Original/Theme_Project/obsidian` |
| `t3code/` | T3 Code 主题 JSON（`claude.json` 为 Claude · 暖纸；`ink-jade.json` 为墨玉） | `~/.t3/userdata/themes/*.json` 与仓库文件为**硬链接**（T3 扫描目录不识别符号链接） |
| `firefox/` | Firefox 主题（`userChrome.css`、`userContent.css`） | 当前 Firefox profile 的 `chrome/` 下两个符号链接 |
| `antigravity/` | Google Antigravity 桌面端主题（`theme.css` + `install.sh` / `patch_app.py` 注入补丁） | `~/.config/antigravity-claude/theme.css`（由 `install.sh` 同步）；`~/.local/bin/antigravity` 启动器执行 `~/.local/opt/antigravity-claude/Antigravity` 修补副本 |

## Git 工作流

- `main`：稳定主线，Obsidian 与 Firefox 的符号链接都指向这里。
- `dev`：在独立工作树 `Project/Original/Theme_Project-dev` 里继续开发；改完测试后合并回 `main`。
- 历史提交由原 `claude-obsidian-theme`、`firefox-claude-theme` 仓库导入保留。

## 说明

- 所有主题均不覆盖字体 / 字号；仅修改配色、纹理、边框与部件细节。
- Antigravity 的修补副本在 `/opt` 之外：pacman 更新 Antigravity 后重新执行 `antigravity/install.sh` 即可重建；单独修改 `antigravity/theme.css` 后重跑脚本只同步 CSS。详见 `antigravity/README.md`。
- T3 Code 如果通过 `t3_theme_set` 重新发布主题，可能会把主题文件替换成普通文件从而断开硬链接；重新执行 `ln -f Project/Original/Theme_Project/t3code/<name>.json ~/.t3/userdata/themes/<name>.json` 即可恢复。
- Firefox 的 `user.js` 里已启用 `toolkit.legacyUserProfileCustomizations.stylesheets`，改完需完全退出并重启 Firefox。
