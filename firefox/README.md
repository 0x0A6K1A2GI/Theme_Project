# Claude · 暖纸 — Firefox Theme

Firefox chrome + Reader View theme matching the Obsidian / T3 Code Claude paper palette.

## Files

- `userChrome.css` — browser UI (tabs, toolbars, address bar, sidebar, menus, popups, page texture).
- `userContent.css` — Reader View (`about:reader`) paper styling (fibres, mottling, vignette and grain, light + dark) and a classical “藏書閣” redesign for the built-in New Tab (`about:newtab` / `about:home`): aged-paper frame, cinnabar seal, tilted book-slip top sites, paper widget cards and ink watermark. Regular websites are untouched.

No `font-family` / `font-size` rules are included — typography follows Firefox.

## Install

1. Copy (or symlink) both CSS files into `<profile>/chrome/`.
2. Enable custom stylesheets by adding this line to `<profile>/user.js` (or set the same pref in `about:config`):

   ```js
   user_pref("toolkit.legacyUserProfileCustomizations.stylesheets", true);
   ```

3. Restart Firefox.
