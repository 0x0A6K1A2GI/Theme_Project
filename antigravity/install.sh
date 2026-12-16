#!/usr/bin/env bash
# Build a user-local, theme-patched copy of Antigravity and point the launcher at it.
#
# Usage: ./install.sh
# Optional env overrides:
#   AGY_SRC_APP=/opt/Antigravity          # packaged source install (pacman)
#   AGY_TARGET_ROOT=$HOME/.local/opt/antigravity-claude
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
SRC_APP="${AGY_SRC_APP:-/opt/Antigravity}"
TARGET_ROOT="${AGY_TARGET_ROOT:-$HOME/.local/opt/antigravity-claude}"
TARGET_APP="$TARGET_ROOT/Antigravity"
STAMP_FILE="$TARGET_ROOT/.source-asar.sha256"
CSS_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/antigravity-claude"
CSS_DEST="$CSS_DIR/theme.css"
LAUNCHER="$HOME/.local/bin/antigravity"

if [[ ! -x "$SRC_APP/antigravity" || ! -f "$SRC_APP/resources/app.asar" ]]; then
  echo "error: Antigravity not found at $SRC_APP" >&2
  exit 1
fi
if [[ ! -f "$SCRIPT_DIR/theme.css" ]]; then
  echo "error: theme.css not found beside install.sh" >&2
  exit 1
fi

mkdir -p "$TARGET_ROOT" "$CSS_DIR" "$(dirname -- "$LAUNCHER")"
SRC_STAMP="$(sha256sum "$SRC_APP/resources/app.asar" | awk '{print $1}')"

if [[ ! -x "$TARGET_APP/antigravity" || ! -f "$TARGET_APP/resources/app.asar" || ! -f "$STAMP_FILE" || "$(cat "$STAMP_FILE" 2>/dev/null || true)" != "$SRC_STAMP" ]]; then
  echo "Syncing Antigravity into $TARGET_APP ..."
  rm -rf "$TARGET_APP"
  cp -a --no-preserve=ownership "$SRC_APP" "$TARGET_APP"
  # Keep the setuid root sandbox helper pointing at the packaged install.
  rm -f "$TARGET_APP/chrome-sandbox"
  ln -s "$SRC_APP/chrome-sandbox" "$TARGET_APP/chrome-sandbox"
  python3 "$SCRIPT_DIR/patch_app.py" "$SRC_APP/resources/app.asar" "$TARGET_APP/resources/app.asar"
  printf '%s\n' "$SRC_STAMP" > "$STAMP_FILE"
else
  echo "Patched Antigravity copy is up to date: $TARGET_APP"
fi

# Keep the live CSS copy synced with the repository source.
cp "$SCRIPT_DIR/theme.css" "$CSS_DEST"
echo "Installed CSS: $CSS_DEST"

if [[ ! -f "$LAUNCHER" || "$(cat "$LAUNCHER")" != *"$TARGET_APP/antigravity"* ]]; then
  if [[ -f "$LAUNCHER" && ! -f "$LAUNCHER.pre-claude-theme.bak" ]]; then
    cp -p "$LAUNCHER" "$LAUNCHER.pre-claude-theme.bak"
  fi
  python3 - "$LAUNCHER" "$TARGET_APP/antigravity" <<'PY'
import os, sys
launcher, target = sys.argv[1], sys.argv[2]
if os.path.exists(launcher):
    text = open(launcher, encoding="utf-8").read()
else:
    text = "#!/bin/sh\n"
lines = text.splitlines()
replaced = False
for i, line in enumerate(lines):
    if line.startswith("exec "):
        lines[i] = f'exec "{target}" "$@"'
        replaced = True
        break
if not replaced:
    lines.append(f'exec "{target}" "$@"')
content = "\n".join(lines) + "\n"
tmp = launcher + ".tmp"
with open(tmp, "w", encoding="utf-8") as f:
    f.write(content)
os.chmod(tmp, 0o755)
os.replace(tmp, launcher)
PY
  echo "Updated launcher: $LAUNCHER"
else
  echo "Launcher already points at the patched copy: $LAUNCHER"
fi

echo "Done. Quit Antigravity completely and reopen it from the launcher/desktop icon."
