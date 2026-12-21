# ChatGPT Desktop · Claude 暖纸主题

ChatGPT Desktop（Linux 版 Electron 应用，`chatgpt-desktop` 包，Codex shell）的 Claude 暖纸主题。配色、纸纹与组件细节沿用 Antigravity 版本；与仓库其他主题不同，本主题按本机字体方案显式应用：拉丁 / 数字用 Literata 衬线体，中文用 LXGW WenKai GB Screen（回退 LXGW WenKai Screen / Sarasa Gothic SC），代码与等宽区域用 Maple Mono NF CN。不改字号、字重与字距。

## 原理

- `install.sh` 会把 `/usr/lib/chatgpt`（约 1.6 GB）复制到 `~/.local/opt/chatgpt-desktop-claude/chatgpt`，并给副本里 `resources/app.asar` 的 `.vite/build/early-bootstrap.js` 追加一个钩子。
- 钩子监听 `app.on('web-contents-created')`，对 `window` 与 `browserView` 类型 webContents 的每次 `dom-ready` 调用 `insertCSS(theme.css, { cssOrigin: 'user' })`；窗口重载、页面切换都会重新注入。
- 主题 CSS 读取自 `~/.config/chatgpt-desktop-claude/theme.css`（可用 `$CHATGPT_DESKTOP_THEME_CSS` 覆盖）。
- `~/.local/bin/chatgpt` 是指向修补副本 `codex-launcher` 的符号链接（PATH 中优先于 `/usr/bin/chatgpt`）；`codex-launcher` 自己解析同目录的 `ChatGPT`，并继续支持 `~/.config/chatgpt-flags.conf` 与 Wayland 参数。
- CSS 覆盖 ChatGPT 的设计令牌：`--app-color-*`、`--color-*`、`--color-token-*`、`--codex-*` 与暖色灰阶（使用 `light-dark()`，保留浅色 / 深色 / 跟随系统切换）；另处理纸纹三层、选区、滚动条、侧栏选中会话行、用户气泡、Markdown 标题 / 链接 / 引用 / 表格 / 行内代码 / 代码块 / `kbd` / `hr`、输入框与发送按钮。
- ChatGPT Desktop 会在 `<html>` / `<body>` 内联注入应用内字体设置的 `--font-ui-family`，fontconfig 的 Literata 规则会被它挡住而失效；因此主题显式以 `!important` 覆盖 `--font-ui-family`、`--font-sans*`、`--font-serif`、`--font-mono*` 等字体令牌。
- 纸纹强度与此刻的配色与 `antigravity/theme.css` 相同（同一套 `--claude-*` 色值、同样的 fiber/mottle/vignette/grain 0.14）。

## 安装 / 更新

```bash
./install.sh
```

首次会复制约 1.6 GB 应用副本并修补 `app.asar`；之后**完全退出 ChatGPT Desktop 再重新打开**（桌面图标或终端 `chatgpt` 均可）。

- 只修改 `theme.css`：重跑 `./install.sh` 会快速同步 CSS（不复制应用）。
- 系统包更新 `chatgpt-desktop` 后：重跑 `./install.sh` 会按新的 `app.asar` 重建修补副本。
- 字体依赖：Literata、LXGW WenKai GB Screen（或 LXGW WenKai Screen）与 Maple Mono NF CN 需已安装；缺失时自动回退到列表中的下一字体。
- 如果刚安装后终端仍指向旧命令，新开一个 shell 或执行 `hash -r`。

## 卸载

```bash
rm -f ~/.local/bin/chatgpt
rm -rf ~/.local/opt/chatgpt-desktop-claude ~/.config/chatgpt-desktop-claude
```

然后完全退出并重新打开 ChatGPT Desktop（会回到 `/usr/bin/chatgpt` 原版）。
