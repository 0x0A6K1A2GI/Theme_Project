# Claude — Obsidian Theme

A warm, editorial Obsidian theme inspired by Claude / Anthropic.

- **Scope**: colors, surfaces, borders, radius, shadows and spacing only.
- **Typography**: zero `font-family` / `font-size` / `font-weight` / `letter-spacing` declarations — all typography follows Obsidian and the user's Appearance settings.
- **Modes**: light and dark palettes, Style Settings optional (corner radius, grain opacity).

## Files

- `manifest.json` — Obsidian theme manifest (name `Claude`).
- `theme.css` — the whole theme.

## Installed in vault

The active vault (`Learning`) loads this repository directly through a symlink:

`Learning/.obsidian/themes/Claude` → `Project/Original/Theme_Project/obsidian`

## Git workflow

- `main` is the stable mainline (what Obsidian currently renders).
- `dev` is checked out in a separate worktree for ongoing development:
  `Project/Original/Theme_Project-dev`
- Work in the dev worktree, test, then merge back to `main`.

## Preview theme in another vault

Copy or symlink `manifest.json` + `theme.css` into `<vault>/.obsidian/themes/Claude/`.
