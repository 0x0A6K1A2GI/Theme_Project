# Claude Desktop 动效研究

本文记录给 Claude Desktop 暖纸主题增加动效的可行路径、DOM/状态钩子、原生动效基线与风险点，基于 `claude-desktop 19.39161.4-1` 的安装产物分析（`resources/app.asar`、`resources/ion-dist.asar`）。

## 结论摘要

- **纯 CSS 能覆盖大部分需求**：主题通过 `webContents.insertCSS(css, { cssOrigin: 'user' })` 注入，可以使用 `@keyframes`、`transition`、`@starting-style`、`sibling-index()`、`animation-timeline: view()/scroll()`、`@property` 等现代特性；应用自身已经在用其中大部分。
- **应用原生动效体系已经比较完整**，主题不应重造，而是补齐原生没有的层：侧栏悬停/选中过渡、按钮背景过渡、消息入场、工具签纸感细节、手绘线显影、活动指示呼吸等。
- **最大的约束：应用自己用 WAAPI 对 `[data-index]` 行和 `[data-working-row]` 做 FLIP 位移动画**（`transform`），主题不要在这些容器上再写 `transform`/`translate`/`scale` 动画，否则会互相覆盖。需要动效时作用于内部元素（气泡、`.prose`、图标、伪元素），或只动 `opacity`。
- **优先只做 CSS**；需要区分“新到达的消息”与“历史消息重新挂载”时，再扩展 `patch_app.py` 的注入钩子，额外注入一小段 JS（MutationObserver 打标记），不要碰 React 管理的文本节点。
- **必须同时遵守系统 `prefers-reduced-motion: reduce` 与应用内设置 `[data-reduce-motion="true"]`**；所有新动效只动 `opacity`、`translate`、`scale`、`clip-path` 与颜色类属性。

## 1. 注入机制与能力边界

现有注入（见 `patch_app.py`）：

- 在 `app.asar` 的 `.vite/build/index.js` 末尾追加钩子；`app.on('web-contents-created')` 只处理 `getType() === 'window'`，`dom-ready` 时读取 `~/.config/claude-desktop-claude/theme.css` 并 `insertCSS(..., { cssOrigin: 'user' })`。
- 好处：所有主窗口/快速窗口/关于窗口都注入，不进入内嵌 webview；`cssOrigin: 'user'` 下普通声明即可压过应用 `@layer` 样式，`!important` 压过应用 `!important`。
- 限制：
  - 只能改样式，不能改 DOM 结构/类名逻辑；伪元素、`:has()`、状态属性选择器是主要手段。
  - 注入发生在 `dom-ready`，页面首次绘制可能先闪一下原生样式；不要做全屏开场动画放大这个问题。
  - 应用启动参数带 `--remote-debugging-port` 等调试/网络覆盖开关会直接拒绝启动（`index.pre.js` 中的守卫），不能用 CDP 远程检查 DOM；选择器应以安装包内的 CSS/JS 为准并用真机目测验证。
  - CSS 选择器依赖应用构建产物；`19.39161.4` 的类名/`data-*` 不是稳定 API，更新后需回归（现有 `theme.css` 已依赖大量同类钩子）。

如果以后要注入 JS：在 `dom-ready` 之后 `contents.executeJavaScript(...)`，读取 `~/.config/claude-desktop-claude/` 下的可选脚本；脚本只加非 React 约定属性（如 `data-claude-enter`）并自行清理，不插入/移动 React 管理的节点。

## 2. 原生动效基线

应用 CSS（`ion-dist.asar` 内 `c6a992d55-*.css`）已定义一套 token，主题可直接复用：

| Token | 值 |
| --- | --- |
| `--cds-dur-snap` | `.12s` |
| `--cds-dur-fast` | `60ms` |
| `--cds-dur-base` | `.2s` |
| `--cds-dur-sheet` | `.3s` |
| `--cds-dur-slow` | `.45s` |
| `--cds-ease-out` | `cubic-bezier(0, 0, .2, 1)` |
| `--cds-ease-snap` | `cubic-bezier(.32, .72, 0, 1)` |
| `--cds-ease-fade` | `cubic-bezier(.1, 1.18, 0, 1)` |
| `--cds-ease-overshoot` | `cubic-bezier(.34, 1.3, .64, 1)` |

原生已有动效（不需要重复实现）：

- 组件级 keyframes：`cds-reveal-in/out`、`cds-fade-in`、`cds-arrive`、`cds-slide-in-*`、`cds-chip-in`、`cds-pill-*`、`cds-resolve-*`、`cds-skeleton-breathe`、`cds-shimmer*`、`cds-progress-*`、`cds-dot-pulse`、`cds-working-dot-*`。
- 弹层/浮层：`.cds-dialog-card`（`opacity, scale, filter`，`--cds-dur-base` + `--dialog-ease`）、`.cds-dialog-backdrop`、`.cds-tooltip-motion`（`opacity, scale`，`--cds-dur-snap`）、Toast（`.cds-toast-row` 透明度/可见性过渡）。
- 消息操作按钮：`[data-reveal][data-cds="MessageActions"]` 用 CSS 变量 `--cds-message-actions-opacity` + `scale` 做淡入缩放（`--cds-message-actions-reveal-in-duration: var(--cds-dur-snap)`，延迟 `.1s`）。
- 附件 chip：`[data-cds-attachment]` 有 transform/opacity 过渡，并配合 View Transitions（`active-view-transition-type(cds-attachments)`）。
- 折叠/展开：工具行展开用 `.motion-safe:animate-[cds-grid-rows-in_0.3s_cubic-bezier(0.25,0.1,0.35,1)]`（`grid-template-rows: 0fr → 1fr`）；另外 JS 里有 `data-open-decision` / `data-closed-decision` / `data-decision-stack` 的 FLIP 处理。
- 转写行 FLIP：`c94540107-*.js` 中对带 `data-index` 的子节点和 `[data-working-row]` 用 WAAPI 做纵向位移，时长/缓动读取 `--cds-dur-sheet` / `--cds-ease-out`。
- 滚动联动：`.scroll-fade-y`、sticky edge、页面标题/标签栏用 `animation-timeline: scroll()`。
- 所有原生动效普遍同时检查 `@media (prefers-reduced-motion: reduce)` 与 `[data-reduce-motion="true"]`，并且用了 `motion-safe:` / `motion-reduce:` 工具类。

主题 `theme.css` 目前只做了少量动效：工具行 hover（bg/border/color，150ms）、工具面板内行（140ms）、圆点（140ms）、composer 卡片（box-shadow/bg，180ms）；其余纸面细节都是静态的。

## 3. 可用 DOM / 状态钩子

| 区域 | 选择器 / 属性 | 说明 |
| --- | --- | --- |
| 转写行 | `[data-transcript-row]`、`[data-index]`、`[data-turn-key]` | `[data-index]` 行被原生 FLIP 移动，**不要在上面加 transform** |
| 用户消息 | `[data-cds="UserMessage"]`、`.cds-message-bubble` | 气泡本身有主题的渐变描边，适合做入场 |
| 助手消息 | `[data-cds="AssistantMessage"]`、`[data-cds="Prose"]`、`.prose` | 流式中外层还有 `[data-transcript-row] > [data-reply-scope] > [data-is-streaming="true"]` |
| busy 状态 | `[data-cds="AssistantMessage"][data-busy]`、`[data-cds="ChatComposer"][data-busy]` | 应用内部回复选择器直接用了这两个 |
| 工具行 | `.cds-row-line`、`[data-cds-row-toggle]`、`[data-cds-row-panel]` | 展开状态见 `aria-expanded="true"` / `data-state="open"` / `data-expanded="true"` / `data-open`（主题已兼容多种）；行内还有 `.cds-row-stretch`、`[data-cds="TurnStatus"]`、`[data-cds="TurnStatusStep"]` |
| 侧栏 | `.dframe-sidebar`、`.sb-row`、`li.sb-row[data-selected]`、`[data-row-nav]`、`[data-new-row]`、`.df-leading-slot`、`.sb-head` | 行悬停填充由原生 `--row-fill`/`--cds-fill-ghost-hover` 控制，**原生没有 transition**；悬停操作按钮 `.sb-row > button { opacity: var(--shown,0) }` 也是瞬变 |
| 侧栏会话状态 | `.sb-row[data-state="running"] > .sb-dot`、`[data-state="awaiting"] > .sb-dot`、`[data-state] > .sb-dot` | 适合做“正在运行”的朱砂呼吸点 |
| 按钮 / 图标 | `.cds-btn`、`.cds-btn-paint`、`[data-cds="Icon"]`、`.cds-btn-back` | `.cds-btn-paint` 负责背景层，原生只过渡 `box-shadow`；背景色切换是瞬变 |
| Composer | `[data-cds-part="composer-card"]`、`[data-cds="ChatComposer"]`、`[data-cds="ChatComposerEditor"]`、`[data-cds="ChatComposerActions"]` | 主题已有 focus shadow 过渡 |
| 菜单/弹窗 | `.cds-dialog`、`.cds-dialog-card`、`.cds-dialog-backdrop`、`[data-cds-popup]`、`[role="menu"]`、`[data-cds="Accordion"]` | 原生已有入场动画；主题的工具行作用域特意排除了这些区域 |
| 状态指示 | `[data-is-streaming="true"]`、`[data-working-row]`、`.cds-dot`、`.cds-working-dot-halo`、`[data-cds="ShimmerText"]`、`[data-cds="WorkingMark"]`、`[data-cds="Spinner"]` | 流式/思考中；`[data-motion-rest]` 可用于静息 |
| 其他 | `[data-cds="Toast"]`、`.cds-toast-row`、`.cds-chip-in`、`[data-cds="Card"]`、`[data-cds="DataTable"]` | 卡片 hover 底色原生也是瞬变 |

## 4. 必须避开的坑

1. **不要动 `[data-index]` / `[data-transcript-row]` / `[data-working-row]` 的 `transform`、`translate`、`scale`**。原生 FLIP 用 WAAPI 操作这些元素的 `transform`，会在动画期间覆盖 CSS 值。要位移就放到内层（气泡、`.prose`）或使用 `opacity`。
2. **`translate`/`scale` 独立属性优于 `transform`**：应用也在用独立属性（例如 MessageActions 用 `scale`），且独立属性不会覆盖已有的 `transform`。但作用在同一个元素时仍会叠加/冲突，先确认元素上没有原生动画。
3. **不要用 `animation` 简写去改原生带动画的元素**（如 `.cds-dot`、`.cds-working-dot-halo`、`.cds-shimmer-text`），否则会覆盖原生动效；需要扩展时作用在子元素/伪元素，或显式写 `animation-name` 追加并确认不会顶掉原有 name。
4. **应用保留的折叠节点**：主题注释已记录 React 会在折叠后保留 `[data-cds-row-panel]`；依赖 `:last-child` 或挂载触发 `animation` 的写法可能不再重放，展开动效最好绑定到 `aria-expanded="true"` / `data-state="open"` 这类状态选择器（用 `:has()`），或交给 JS 标记。
5. **应用更新会改 DOM/哈希文件名**：所有选择器都是对 `19.39161.4` 的观测；升级 `claude-desktop` 后需要重跑 `install.sh` 并回归动效。
6. **性能**：只动 `opacity` / `translate` / `scale` / `clip-path`；颜色过渡只放在小元素上；不要在整窗/大面积元素上过渡 `box-shadow`、`filter`、`backdrop-filter`，也不要引入 `mix-blend-mode`（README 已记录全屏合成层重绘问题）。

## 5. 动效候选（按推荐优先级）

### A. 交互微反馈（纯 CSS，低风险，建议先做）

1. **按钮背景与图标颜色过渡**
   `.cds-btn-paint` 原生只过渡 `box-shadow`，hover 换 `background-color` 时是瞬变；`[data-cds="Icon"]` 颜色跟随主题 hover 变色也没有过渡。
   ```css
   html.cds-root .cds-btn-paint {
     transition:
       background-color 140ms var(--cds-ease-out),
       box-shadow var(--cds-dur-fast) var(--cds-ease-out) !important;
   }
   html.cds-root [data-cds="Icon"] {
     transition: color 140ms var(--cds-ease-out), opacity 140ms var(--cds-ease-out) !important;
   }
   ```
   注意：不要给 `.cds-btn` 整体写 `transition` 简写，可能顶掉个别按钮的 `transition-transform` 等工具类；按需只补颜色属性。

2. **侧栏行悬停/选中平滑化**
   原生 `.sb-row:hover` 直接切 `background-color`，`.sb-row > button` 用 `opacity: var(--shown, 0)` 直接显隐；`.sb-row` 的选中态在主题里用 `box-shadow` 画朱砂竖线与描边。
   ```css
   html.cds-root .dframe-sidebar .sb-row {
     transition:
       background-color 130ms var(--cds-ease-out),
       box-shadow 160ms var(--cds-ease-out),
       color 130ms var(--cds-ease-out) !important;
   }
   html.cds-root .dframe-sidebar .sb-row > button {
     transition: opacity 120ms var(--cds-ease-out) !important;
   }
   html.cds-root .dframe-sidebar .df-leading-slot {
     transition: color 130ms var(--cds-ease-out) !important;
   }
   ```
   选中行左侧竖线会随 `box-shadow` 渐入；若想更“纸签”，下一步可把竖线改成 `::before` 并用 `scaleY(0→1)` 从顶部展开（需确认 `.sb-row` 定位与已有伪元素不冲突）。

3. **链接与表格行**
   ```css
   html.cds-root .prose a,
   html.cds-root .prose a:hover {
     transition: color 140ms var(--cds-ease-out), text-decoration-color 140ms var(--cds-ease-out) !important;
   }
   html.cds-root .prose tbody td {
     transition: background-color 140ms var(--cds-ease-out) !important;
   }
   ```

4. **纸签轻抬（工具行、表格、卡片，1px 级）**
   用独立属性 `translate: 0 -1px`，把 `translate`、`box-shadow` 加入现有 hover 规则的 transition，并在 `@media (hover: hover)` 下启用。
   ```css
   @media (prefers-reduced-motion: no-preference) and (hover: hover) {
     html.cds-root .cds-row-line:not(.dframe-sidebar *, .cds-dialog *, [role="dialog"] *, [data-cds-popup] *, [role="menu"] *, [data-cds="Accordion"] *):has([data-cds-row-toggle]):not([data-cds-row-panel] *):hover {
       translate: 0 -1px;
     }
   }
   ```
   同时把主题现有工具行 transition（`theme.css` 1083/1191 行）补上 `translate 140ms var(--cds-ease-out), box-shadow 140ms var(--cds-ease-out)`。幅度保持 1px，避免“网页卡片”感压过纸张感。

### B. 纸面入场（纯 CSS 可行，但需处理“只给新内容播放”）

5. **用户消息气泡 · 墨落**
   新发送的用户消息气泡从下方 4–6px 落定并淡入；作用在 `.cds-message-bubble`（不要在 `[data-transcript-row]` 上动 transform）。
   ```css
   @keyframes claude-ink-settle {
     from { opacity: 0; translate: 0 6px; scale: .996; }
     to   { opacity: 1; translate: 0 0; scale: 1; }
   }
   @media (prefers-reduced-motion: no-preference) {
     html.cds-root [data-cds="UserMessage"] .cds-message-bubble {
       animation: claude-ink-settle 220ms var(--cds-ease-out) both;
     }
   }
   ```
   风险：会话切换/历史重新挂载时所有气泡会一起播一遍。两种收敛方式：
   - **纯 CSS 收敛**：只选最后一行/流式中区域（如 `[data-transcript-row]:last-child` 或 `:has([data-is-streaming="true"])`，以实际 DOM 为准），历史行不动。
   - **JS 收敛（推荐，更稳）**：MutationObserver 只给初次加载之后新插入的行加 `data-claude-enter`，动画结束移除；`data-claude-enter` 上挂 `claude-ink-settle`。

6. **助手回复开始流式输出时轻微淡入**
   只对 `[data-is-streaming="true"]` 容器下的 `.prose` 做 160ms `opacity` 淡入（或 3px 位移，确认不在 FLIP 目标上），避免流式期间反复触发。

7. **工具行展开时的内层梯队淡入**
   如果展开后内层 `.cds-row-line` 是重新挂载的，可用 `sibling-index()` 做 20–30ms 级联：
   ```css
   @keyframes claude-ledger-in {
     from { opacity: 0; translate: 0 -2px; }
     to   { opacity: 1; translate: 0 0; }
   }
   ```
   配合 `animation-delay: calc(min(sibling-index() - 1, 8) * 28ms)`（应用 `cds-chip-in` 已使用 `sibling-index()`，Chromium 支持）。若节点在折叠后保留，必须把动画绑定到展开状态选择器上才会重放——需真机验证 DOM 后再决定。

8. **工具行展开箭头**
   若箭头图标本身没有旋转过渡，可在展开态的图标上加 `rotate` 过渡；需先确认 `[data-cds-row-toggle]` 内 `[data-cds="Icon"]` 的具体指向（避免把非箭头图标也转了）。

### C. 手绘纸感细节（纯 CSS，scroll-driven）

9. **`hr` 手绘线入场显影**
   主题已经给 `.prose hr` 了两端渐隐的渐变线；用 View Timeline 在滚动进入视口时从中间向两端展开：
   ```css
   @keyframes claude-rule-draw {
     from { clip-path: inset(0 50% 0 50%); }
     to   { clip-path: inset(0); }
   }
   @supports (animation-timeline: view()) {
     @media (prefers-reduced-motion: no-preference) {
       html.cds-root .prose hr {
         animation-name: claude-rule-draw;
         animation-timing-function: linear;
         animation-fill-mode: both;
         animation-timeline: view();
         animation-range: entry 0% entry 60%;
       }
     }
   }
   ```
   不支持 View Timeline 或减少动效时自动退化为静态线，不需要 fallback 样式。

10. **引用块竖线/表格纸签**
    - `blockquote` 可在 `::before` 上用 `scaleY(0 → 1)`（`transform-origin: top`）做滚动进入时竖线生长，同时把原生 `border-left` 设为透明；
    - 表格 `tbody td` 悬停底色过渡（见 A.3），纸张投影保持静态或只在 hover 时轻抬 1px。
    两者都属于“看到才出现”的显影，不与主流程动效抢注意力。

### D. 活动/流式指示（ambient，克制）

11. **侧栏运行中会话的呼吸圆点**
    原生 `[data-state="running"] > .sb-dot` 只是静态圆点，可加 2.4–2.8s 的轻微呼吸；用朱砂强调色更符合主题。
    ```css
    @keyframes claude-cinnabar-breathe {
      0%, 100% { opacity: 1; scale: 1; }
      50%      { opacity: .55; scale: 1.18; }
    }
    @media (prefers-reduced-motion: no-preference) {
      html.cds-root .dframe-sidebar .sb-row[data-state="running"] > .sb-dot {
        animation: claude-cinnabar-breathe 2.6s ease-in-out infinite;
      }
    }
    ```
    `.sb-dot` 尺寸约 6px，`scale` 膨胀 0.5px 级别，不会造成布局抖动。

12. **思考/工作中圆点与 halo 调暖**
    不改原生 `cds-working-dot-halo` 动画本身；优先通过 `--cds-role-accent-*` / `fill-dot` 等令牌（主题已有赤陶 ramp）让原生呼吸自然变暖。若需要更强的存在感，给 `[data-cds="WorkingMark"]` 外层加伪元素光环，而不是覆写内部动画元素。

13. **composer 聚焦轻抬 + 朱砂光标**
    ```css
    html.cds-root [data-cds-part="composer-card"] {
      transition: box-shadow 180ms var(--cds-ease-out), background-color 180ms var(--cds-ease-out), translate 180ms var(--cds-ease-out) !important;
    }
    html.cds-root [data-cds-part="composer-card"]:has([data-cds="ChatComposerEditor"]:focus-within) {
      translate: 0 -1px;
    }
    html.cds-root [data-cds="ChatComposerEditor"] {
      caret-color: var(--claude-accent) !important;
    }
    ```

### E. 需要 JS 钩子的增强（第二阶段）

14. **可靠的新消息/新工具行入场**：在现有 `app.asar` 钩子里追加 `executeJavaScript`，安装 `MutationObserver`：
    - 启动完成后才生效（先给 `<html>` 打 `data-claude-motion-ready`，跳过首屏与历史回填）；
    - 新插入的 `[data-transcript-row]` / `[data-cds="UserMessage"]` / 新工具行加 `data-claude-enter` 与递进序号，`animationend` 后清理；
    - 可检测流式开始/结束切换 `data-claude-streaming` 类，便于做仅在生成期间存在的微动效。
15. **FLIP / 共享元素**：侧栏选中指示块滑移、tabs 下划线（原生已有 translate 过渡）等跨元素位移动画，CSS 单独完成很别扭，可在 JS 里量旧/新 rect 后用 WAAPI 播放 ghost 元素动画；不与 React 节点结构耦合。
16. **不要做的**：对 React 管理的文本节点做逐词包裹/切分来实现“打字机/逐词浮现”，会破坏 reconciliation 与选择/复制；Streaming 文本的动效应停留在容器层（`opacity`、原生 `ShimmerText`）。

## 6. 建议的动效语言（与暖纸主题一致）

- **时长**：微交互 120–140ms；入场 200–240ms；面板/抽屉沿用原生 300ms；不用超过 450ms 的常规过渡。
- **缓动**：落定用 `cubic-bezier(.2, .8, .2, 1)` 或原生 `--cds-ease-out`；不做夸张回弹，只有 6px 小圆点的呼吸允许柔和缩放。
- **位移幅度**：入场 4–6px，悬停抬升 1px，按下缩放 `.97`（仅按钮级）。
- **克制的无限动画**：只允许“正在运行”的点/光环呼吸；其余动画一次性、随状态触发。
- **主题 token 草案**（放进 `.cds-root` 公共块，沿用主题命名风格）：
  ```css
  --claude-dur-micro: 130ms;
  --claude-dur-enter: 220ms;
  --claude-dur-lift: 150ms;
  --claude-ease-settle: cubic-bezier(.2, .8, .2, 1);
  ```

## 7. Reduce Motion 策略

每个新增动效都必须同时覆盖两套机制（与原生及现有 `theme.css` 的工具行/composer 规则保持一致）：

```css
@media (prefers-reduced-motion: reduce) {
  /* 把所有 claude-* 动画/位移动效列在这里，animation/transition: none !important */
}
html.cds-root:is([data-reduce-motion="true"], [data-reduce-motion="true"] *) { /* 同上，或用 :is() 包住具体选择器 */ }
```

只关闭位移/缩放/无限动画；颜色类的 120–140ms 过渡可保留（或在 reduce 下同样归零，二选一即可，建议统一归零，逻辑更简单）。

## 8. 验证清单

- [ ] 只改 `theme.css` 后执行 `claude-desktop/install.sh` 同步（不重新复制应用）并完全重启 Claude；观察首屏是否被入场动画污染。
- [ ] 新发用户消息 / 新助手流式回复各出现一次入场，历史会话切换和虚拟滚动回填时不重播。
- [ ] 工具行展开/折叠不改变现有排版、圆点、竖线对齐；独立 diff 面板保持对称不动。
- [ ] 侧栏 hover、选中、运行点呼吸在亮/暗/系统模式均正常，行高无抖动。
- [ ] 打开系统“减少动态效果”与应用内对应设置后，所有新增动效停止。
- [ ] 长会话滚动/流式输出时 CPU/GPU 没有明显上升；无全屏重绘层。
- [ ] `git diff` 只新增 `claude-*` 命名，无覆盖原生关键帧/工具类的意外级联。

## 9. 下一步建议

1. 先落 **A（交互微反馈）+ D 的侧栏运行点 + C 的 `hr` 显影**：纯 CSS、改动面小、可逐条回滚。
2. 再根据实机 DOM 确认消息挂载行为，决定 B 的入场走纯 CSS 最后一行方案还是扩展 JS 钩子的 `data-claude-enter` 方案。
3. 工具行内层梯队淡入、chevron 旋转等依赖展开 DOM 细节的项，先在真机确认节点保留/挂载行为再实现。

## 10. 已落地状态（阶段一）

本分支已先实现第 1 条，全部在 `theme.css` 内并带 reduce-motion / `data-reduce-motion` 关闭规则：

- A.1 按钮背景 `.cds-btn-paint` 与 `[data-cds="Icon"]` 颜色过渡；
- A.2 侧栏 `.sb-row` 悬停/选中底色与描边、`.sb-row > button` 透明度、`.df-leading-slot` 颜色过渡；
- A.3 `.prose a` 与表格单元格底色过渡；
- A.4 工具签纸面 hover 1px 轻抬（展开中的 cap 不动，避免接缝错位）；
- C.9 `hr` 手绘线 View Timeline 居中展开（不支持时自动退化为静态线）；
- D.11 侧栏运行中会话圆点朱砂色 + 呼吸（同时覆盖经典 `.sb-row[data-state="running"] > .sb-dot` 与 hub 侧栏的 `[data-row-decoration] .df-tab-dot-running` 图标；后者原生只做 1.2s 透明度闪烁）；
- D.13 composer 聚焦 1px 轻抬与朱砂光标。

尚未实现并在等待真机验证的：JS 钩子增强（E）。

## 11. 已落地状态（阶段二）

阶段二把 B.5–B.8 落地；除 chevron 过渡外都需要一点 DOM 事实支撑，已从 `ion-dist.asar` 源码核对：

- **B.5 用户消息气泡 · 墨落**
  - `patch_app.py` 的钩子在 `dom-ready` 除了 `insertCSS`，还会 `executeJavaScript` 读取 `~/.config/claude-desktop-claude/motion.js`（可用 `$CLAUDE_DESKTOP_THEME_JS` 覆盖）；`install.sh` 同步该文件，并把 `patch_app.py` 的哈希也计入重建戳。
  - `motion.js` 在首屏转写出现后延迟 700ms（无转写时最多 2.4s）才开始监听新增节点；只对**单个**、位于 `[data-transcript-row]` 内、视口下方（且不在滚动容器上 35%）的新 `[data-cds="UserMessage"]` 气泡加 `data-claude-enter="user"`，多点同批插入（会话切换 / 历史加载）直接跳过；气泡文本做 1.5s 去重。
  - CSS：`.cds-message-bubble[data-claude-enter="user"]` 播放 `claude-ink-settle`（220ms，`opacity 0→1`、`translate 0 6px→0`、`scale .996→1`，`backwards`），`animationend` 或 900ms 后由脚本移除标记。源生 `UserMessage` 没有入场动画（`c94540107` 里 450ms 的 `_enter_1htpu` 只属于特定 coach 场景），因此不会叠加。
- **B.6 流式回复淡入**
  - 原生 `OA` 组件在 Chrome 下用 WAAPI 对 `[data-transcript-live]` 做 1.1s 弹簧 `translateY(10px→0)`（`message-fade-up` 是回退路径），没有透明度变化。主题只在其外层 `[data-transcript-row] [data-reply-scope] > [data-is-streaming="true"]` 加 `claude-reply-fade`（220ms 纯 opacity），不触碰原生 `message-fade-up` 关键帧。
- **B.7 工具行展开梯队**
  - 展开面板 `$0` 组件会给 `[data-cds-row-panel]` 加 `data-open` / `data-closed`，首次打开前节点不存在，折叠后保留挂载（`hidden`）。`motion.js` 监听 `data-open` 属性变化与新插入的 `[data-cds-row-panel][data-open]`，给面板加 `data-claude-open`，并按 DOM 顺序给内部 `.cds-row-line` 写 `--claude-stagger`（封顶 6）。
  - CSS：`[data-cds-row-panel][data-open][data-claude-open] .cds-row-line` 播放 `claude-ledger-in`（220ms，`opacity 0→1`、`transform: translateY(-2px→0)`，`backwards`），`animation-delay: calc(var(--claude-stagger, 0) * 24ms)`。用 `transform` 而不是独立 `translate`，不顶掉行悬停的 `translate: 0 -1px`；折叠时 `data-open` 移除，再次展开会重新触发。
- **B.8 展开箭头**
  - 原生 `DisclosureCaret` 渲染 `[data-cds="Icon"]`（`CaretDownSmall`），靠 `-rotate-90` 类与 `transition-transform duration-fast` 旋转。阶段一给 `[data-cds="Icon"]` 写的 `transition` 简写会把这条旋转过渡顶掉，现改为长写 `transition-property/duration/timing-function`：颜色/透明度 140ms，`rotate/translate/scale/transform` 180ms `--claude-ease-settle`，原生旋转状态类无需改动。
- **Reduce Motion**：新增动画同时列入 `@media (prefers-reduced-motion: reduce)`、根/子级 `[data-reduce-motion="true"]` 与 `[data-motion-rest]` 的 `animation: none !important` 规则；`motion.js` 在这些状态下也不再标记新消息。

真机验证仍需确认：新发消息是否只播一次、会话切换/滚动回填不重播；工具行展开的梯队节奏；箭头旋转观感；以及亮/暗/减少动态效果下的表现。
