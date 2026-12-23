# Claude Desktop · Claude 暖纸主题

Claude Desktop（Linux 版 Electron 应用，`claude-desktop` 包）的 Claude 暖纸主题。由 `theme.css`（仅颜色 / 表面 / 纸纹理 / 边框 / 阴影 / 强调色与部件细节，不覆盖字体与字号）+ 一个很薄的 `app.asar` 注入补丁组成。

## 原理

- `install.sh` 会把 `/usr/lib/claude-desktop` 复制到 `~/.local/opt/claude-desktop-claude/claude-desktop`，并给副本里 `resources/app.asar` 的 `.vite/build/index.js` 追加一个钩子。
- 钩子监听 `app.on('web-contents-created')`，对每个 `window` 类型 webContents 的 `dom-ready` 调用 `insertCSS(theme.css, { cssOrigin: 'user' })`，所以所有 Claude 窗口（主窗口、快速窗口、关于窗口等）都会套用主题；内嵌的 webview / BrowserView 不会被注入。
- 主题 CSS 读取自 `~/.config/claude-desktop-claude/theme.css`（可用 `$CLAUDE_DESKTOP_THEME_CSS` 覆盖）。
- `~/.local/bin/claude-desktop` 启动器（位于 PATH 中优于 `/usr/bin/claude-desktop`）改为执行修补副本，并沿用原启动器的 Wayland 检测与 `~/.config/claude-desktop-flags.conf` 支持。

主题只覆盖 Claude Design System 的 `--cds-*` 令牌（`[data-mode=light|dark|system]`，同时覆盖应用根节点内嵌的 `.cds-root` React 容器），并针对助手 markdown 的引用块 / 行内代码 / 代码块 / `kbd` / `hr` / 列表、选区、滚动条与纸纹叠加做细节处理。由于使用 `cssOrigin: 'user'` + `!important`，优先于应用自带样式，但不会破坏组件内部有意的局部变量覆盖（如表格弱化行）。

增加动效前先看 [MOTION.md](MOTION.md)：原生动效基线、可用 DOM/状态钩子、与原生 FLIP 的冲突点，以及按优先级排列的动效候选与代码草案。

## 安装 / 更新

```bash
./install.sh
```

然后完全退出 Claude 再重新打开（从桌面图标或 `claude-desktop` 启动均可）。

- 只修改 `theme.css`：重跑 `./install.sh` 会同步 CSS（很快，不会复制应用）。
- 系统包更新 `claude-desktop` 后：重跑 `./install.sh` 会按新的 `app.asar` 重建修补副本。

## 卸载

```bash
rm -f ~/.local/bin/claude-desktop
rm -rf ~/.local/opt/claude-desktop-claude ~/.config/claude-desktop-claude
```

然后完全退出并重新打开 Claude（会回到 `/usr/lib/claude-desktop` 的原版）。
