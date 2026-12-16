# Antigravity · Claude 暖纸主题

Google Antigravity 桌面端（Hub UI）Claude 暖纸主题。由 `theme.css`（仅颜色 / 表面 / 纸纹理 / 边框 / 圆角细节 / 强调色，不覆盖字体与字号）+ 一个很薄的启动注入补丁组成。

## 原理

Antigravity 的界面是本地 `language_server` 提供的网页，运行在 Electron `WebContentsView` 里。主题通过用户目录下的修补副本实现：

- `install.sh` 会把 `/opt/Antigravity` 复制到 `~/.local/opt/antigravity-claude/Antigravity`，只给 `resources/app.asar` 内的 `dist/utils.js` 追加一个 `dom-ready` 钩子。钩子在每个 Hub 窗口加载时调用 `webContents.insertCSS(theme.css, { cssOrigin: 'user' })`。
- 当前主题 CSS 安装到 `~/.config/antigravity-claude/theme.css`。
- `~/.local/bin/antigravity` 启动器改为执行修补副本（原启动器备份为 `antigravity.pre-claude-theme.bak`）。

支持应用内浅色 / 深色主题（`body.theme-light` / `body.theme-dark`），并隐藏了冬季节日雪花装饰以免盖住输入框。

## 安装 / 更新

```bash
./install.sh
```

然后完全退出 Antigravity 再重新打开。之后若只修改 `theme.css`，重跑一次 `./install.sh` 会同步 CSS（很快，不需要重新复制应用）。

若 pacman 更新了 `/opt/Antigravity`，重新执行 `./install.sh` 即可基于新版本重建修补副本并重新打补丁。

## 卸载

```bash
# 恢复启动器
mv ~/.local/bin/antigravity.pre-claude-theme.bak ~/.local/bin/antigravity
rm -rf ~/.local/opt/antigravity-claude ~/.config/antigravity-claude
```
