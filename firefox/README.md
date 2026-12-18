# Claude · 暖纸 — Firefox Theme

Firefox chrome + Reader View theme matching the Obsidian / T3 Code Claude paper palette.

## Files

- `userChrome.css` — browser UI (tabs, toolbars, address bar, sidebar, menus, popups, page texture).
- `userContent.css` — Reader View (`about:reader`) paper styling (fibres, mottling, vignette and grain, light + dark) and a bold “藏書閣 · 墨韻星河” redesign for Firefox Home (`about:newtab` / `about:home`): aged paper with an ink-wash mountain landscape and cinnabar sun, mounted scroll search bar with wooden rollers and seals, numbered tilted book-slip top sites, paper archive widgets and a cinnabar seal edit button. Regular websites are untouched.

No `font-family` / `font-size` rules are included — typography follows Firefox.

## Install

1. Copy (or symlink) both CSS files into `<profile>/chrome/`.
2. Enable custom stylesheets by adding this line to `<profile>/user.js` (or set the same pref in `about:config`):

   ```js
   user_pref("toolkit.legacyUserProfileCustomizations.stylesheets", true);
   ```

3. Restart Firefox.
