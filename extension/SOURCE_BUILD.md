# Source build instructions (AMO source package)

This archive contains the source needed to reproduce the submitted
`claude-paper-webthemes` extension package.

## Requirements

- Python 3.10 or newer (standard library only — no pip/npm packages needed)
- No network access is required

## Build

From the archive root:

```bash
python3 extension/build.py
```

This creates:

- `extension/dist/` — unpacked unsigned extension (contains `manifest.json` at its root)
- `extension/dist/claude-paper-webthemes-<version>.xpi` — unsigned XPI

The submitted XPI is the contents of `extension/dist/` zipped with
`manifest.json` at the archive root.

## What the build script generates

`extension/build.py` is a deterministic, non-minifying generator:

- extracts the `--claude-*` palette variables and paper texture SVGs from
  `firefox/userContent.css` and injects them into the tokenized theme CSS
  (`extension/themes/*.css` → `extension/dist/themes/*.css`);
- serializes the theme registry and CSS into
  `extension/dist/generated/themes.js`;
- fills `extension/src/manifest.template.json` with the extension metadata
  from `extension/themes.json`;
- copies the remaining static extension sources from `extension/src/` into
  `extension/dist/src/`;
- zips `extension/dist/` into
  `extension/dist/claude-paper-webthemes-<version>.xpi`.

No minification, bundling, obfuscation, template engine, or remote code is
used. All runtime JavaScript is plain readable source in `extension/src/`.

## Source layout

- `extension/themes.json` — extension metadata and theme registry
- `extension/themes/*.css` — theme CSS sources
- `extension/src/` — manifest template, content/background/shared JS, popup,
  Lumen/Folio new-tab pages and icons
- `extension/build.py` — deterministic build script
- `firefox/userContent.css` — source of the shared palette variables/textures
- `LICENSE` — GPL-3.0-only license text
