# Claude 暖纸 · Web Themes

Claude · 暖纸网页主题的 Firefox WebExtension 版本：把原先分散在 Stylus 里的颜色主题与全网字体收进一个可独立开关、可扩展、可打包的插件。

## 目录结构

| 路径 | 作用 |
| --- | --- |
| `themes.json` | 扩展元信息 + 主题注册表（名称、简介、版本、URL 匹配正则、令牌模式、默认开关、Stylus 兼容信息） |
| `themes/<id>.css` | 各主题的纯 CSS 源码（`/* @@TOKENS@@ */` 由构建脚本替换为 `--claude-*` 色板变量） |
| `src/manifest.template.json` | MV2 manifest 模板，`build.py` 注入名称/版本/ID |
| `src/shared.js` | 主题匹配、设置归一化、`storage.local` 读写等公共逻辑 |
| `src/content.js` | `document_start` 注入匹配主题的 `<style>`，监听设置变化实时启用/停用 |
| `src/background.js` | 安装/启动时初始化设置 |
| `src/popup.{html,css,js}` | 工具栏弹窗：总开关、各主题开关、当前站点暂停、恢复默认 |
| `src/newtab.html` + `src/newtab-router.js` | 新标签页/主页路由：读取 `lumen.newtabTheme`，分发到 Lumen 或 Folio |
| `src/newtab-lumen.{html,css,js}` | **Lumen** 样式：Nocturne / Gallery 明暗切换、动态星野 Canvas、天体仪轨道盘、Literata 大时钟、玻璃搜索框、常用站点与引语 |
| `src/newtab-folio.{html,css,js}` | **Folio** 样式：暖纸编辑/植物标本版画风格，Day / Lamp 暖光明暗，日历印章、活版硬阴影卡片、植物标本卡与引语 |
| `src/icons/` | 扩展与工具栏图标 |
| `build.py` | 生成 `dist/`（含 `generated/themes.js`、主题 CSS、manifest、XPI 包） |
| `dist/` | 构建产物（已 gitignore；运行构建后生成） |

## 构建

```bash
python3 extension/build.py
python3 extension/build.py --check   # 校验 dist 是否与源码同步
```

产物：

- `extension/dist/manifest.json` 及完整扩展目录
- `extension/dist/claude-paper-webthemes-<version>.xpi`

## 加载与安装

- **开发/临时使用**：Firefox 打开 `about:debugging#/runtime/this-firefox` →「临时载入附加组件」→ 选择 `extension/dist/manifest.json` 或 XPI。重启 Firefox 后临时扩展会消失，需重新载入；临时扩展消失期间新标签页和主页会回退/失效，重新载入后恢复。
- **长期使用**：正式版 Firefox 强制扩展签名，未签名 XPI 不能持久安装（`xpinstall.signatures.required=false` 只在 ESR / Developer Edition / Nightly 生效）。需要走 AMO unlisted（自分发）签名，或换用可关闭签名校验的 Firefox 版本。`stylus/install.py` 也只能写入 Stylus 存储，不能安装未签名扩展。
- 若同时保留 Stylus 里的旧样式，请在 Stylus 中停用同名的 `Claude · 暖纸 — *` 样式，避免双份叠加。

### 永久安装：AMO unlisted 签名（推荐）

`dist/claude-paper-webthemes-<version>.xpi` 本身已经是一个可直接提交的扩展包（manifest 在根目录）。两种方式任选：

1. **网页上传，无需 API 凭证**：
   - 登录 Mozilla 账号后打开 <https://addons.mozilla.org/developers/>；
   - 选择「Submit a New Add-on」→ 分发方式选 **On your own / Self-distributed（unlisted）**；
   - 上传 `extension/dist/claude-paper-webthemes-<version>.xpi`，按提示完成验证提交；
   - 在开发者中心的版本页面下载 AMO 返回的 **signed XPI**；
   - Firefox `about:addons` → 右上角齿轮 →「Install Add-on From File…」选择已签名 XPI。之后重启仍保留。
2. **命令行 `web-ext sign`**：
   - 在 <https://addons.mozilla.org/developers/addon/api/key/> 点击生成并复制 **JWT issuer** 与 **JWT secret**（secret 只显示一次）；
   - 运行（用环境变量传凭证，不要写进仓库）：
     ```bash
     AMO_JWT_ISSUER='user:...' AMO_JWT_SECRET='...' npx web-ext sign \
       --source-dir extension/dist \
       --artifacts-dir extension/signed \
       --channel unlisted \
       --api-key "$AMO_JWT_ISSUER" --api-secret "$AMO_JWT_SECRET"
     ```
   - 生成的 `extension/signed/*.xpi` 就是已签名包，用「Install Add-on From File…」永久安装。

> 注意每次重新签名都要把 `themes.json` 里的 `extension.version` 递增（版本号不能重复使用）；提交前确保 `dist` 已用最新 `build.py` 生成。

## 功能与设置

- 6 个主题：全局暖纸、Wikipedia、GitHub、Bilibili、Google、全网字体（Literata + LXGW WenKai Medium + Maple Mono NF CN）。
- 新标签页与主页：`chrome_url_overrides.newtab` 接管新标签页，`chrome_settings_overrides.homepage` 将 Firefox 主页设为同一入口；可在弹窗「新标签页 / 主页」里选择 **Lumen（夜空星图）** 或 **Folio（暖纸编辑）**，选择结果同步到 `settings.newtabTheme` 与 localStorage，路由页自动分发。两个页面都支持明暗主题、时钟/日期、常用站点（favicon + 字母回退）、多搜索引擎切换、`/` 或 `Ctrl/Cmd+K` 聚焦搜索与引语轮换。
- 弹窗左侧显示各主题类型（颜色/字体）；当前页面匹配的主题带「本页」标记。
- 开关即时生效（内容脚本监听 `storage.onChanged`，无需刷新页面）；当前站点可单独暂停全部主题；「恢复默认」重置设置。
- 设置存储：`browser.storage.local` 的 `settings` 对象：

```json
{
  "version": 1,
  "enabled": true,
  "themes": { "global": true, "wikipedia": true, "github": true, "bilibili": true, "google": true, "fonts": true },
  "disabledSites": { "example.com": true }
}
```

## 添加新主题

1. 在 `themes/<id>.css` 写纯 CSS；如需色板变量，放一个 `/* @@TOKENS@@ */` 占位符。
2. 在 `themes.json` 的 `themes` 数组添加条目：
   - `id` / `name` / `shortName` / `description` / `version`
   - `defaultEnabled`
   - `match`：完整 URL 正则（`new RegExp(match).test(location.href)`）
   - `tokens`：`global` / `wikipedia` / `github` / `bilibili` / `google` / `null`
   - `stylus`：`{ "kind": "domain" | "regexp", "target": "..." }`（供 `../stylus/build.py` 导出兼容文件）
3. `python3 extension/build.py` 重新打包；如需同步给旧 Stylus 安装，再运行 `python3 stylus/build.py`。

## 与 Stylus 的关系

`extension/themes/` 是网页主题的唯一源码；`stylus/build.py` 现在只是把同一份主题导出为 `.user.css` 与备份 JSON 的兼容构建，不再维护独立 CSS 源。网页主题后续开发以本扩展为主。
