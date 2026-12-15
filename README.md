# Theme_Project

Claude / Anthropic 暖纸风格主题的统一仓库（obsidian / T3 Code / Firefox）。

## 目录结构

| 目录 | 内容 | 实际安装位置 |
| --- | --- | --- |
| `obsidian/` | Claude Obsidian 主题（`manifest.json`、`theme.css`，v3.3.2） | `Learning/.obsidian/themes/Claude` → `Project/Theme_Project/obsidian` |
| `t3code/` | T3 Code 主题 JSON（`claude.json` 为 Claude · 暖纸；`ink-jade.json` 为墨玉） | `~/.t3/userdata/themes/*.json` 与仓库文件为**硬链接**（T3 扫描目录不识别符号链接） |
| `firefox/` | Firefox 主题（`userChrome.css`、`userContent.css`） | 当前 Firefox profile 的 `chrome/` 下两个符号链接 |

## Git 工作流

- `main`：稳定主线，Obsidian 与 Firefox 的符号链接都指向这里。
- `dev`：在独立工作树 `Project/Theme_Project-dev` 里继续开发；改完测试后合并回 `main`。
- 历史提交由原 `claude-obsidian-theme`、`firefox-claude-theme` 仓库导入保留。

## 说明

- Obsidian 主题不包含任何字体 / 字号覆盖；T3 主题仅修改配色、纹理与部件样式。
- T3 Code 如果通过 `t3_theme_set` 重新发布主题，可能会把主题文件替换成普通文件从而断开硬链接；重新执行 `ln -f Project/Theme_Project/t3code/<name>.json ~/.t3/userdata/themes/<name>.json` 即可恢复。
- Firefox 的 `user.js` 里已启用 `toolkit.legacyUserProfileCustomizations.stylesheets`，改完需完全退出并重启 Firefox。
