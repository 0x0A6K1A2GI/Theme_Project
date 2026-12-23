#!/usr/bin/env bash
# Build a user-local, theme-patched copy of Claude Desktop and point the
# `claude-desktop` launcher at it.
#
# Usage: ./install.sh
# Optional env overrides:
#   CLAUDE_DESKTOP_SRC_APP=/usr/lib/claude-desktop
#   CLAUDE_DESKTOP_TARGET_ROOT=$HOME/.local/opt/claude-desktop-claude
#   CLAUDE_DESKTOP_LAUNCHER=$HOME/.local/bin/claude-desktop
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
SRC_APP="${CLAUDE_DESKTOP_SRC_APP:-/usr/lib/claude-desktop}"
TARGET_ROOT="${CLAUDE_DESKTOP_TARGET_ROOT:-$HOME/.local/opt/claude-desktop-claude}"
TARGET_APP="$TARGET_ROOT/claude-desktop"
STAMP_FILE="$TARGET_ROOT/.source-asar.sha256"
CSS_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/claude-desktop-claude"
CSS_SRC="$SCRIPT_DIR/theme.css"
JS_SRC="$SCRIPT_DIR/motion.js"
CSS_DEST="$CSS_DIR/theme.css"
JS_DEST="$CSS_DIR/motion.js"
LAUNCHER="${CLAUDE_DESKTOP_LAUNCHER:-$HOME/.local/bin/claude-desktop}"

if [[ ! -x "$SRC_APP/claude-desktop" || ! -f "$SRC_APP/resources/app.asar" ]]; then
  echo "error: Claude Desktop not found at $SRC_APP" >&2
  exit 1
fi
if [[ ! -f "$CSS_SRC" ]]; then
  echo "error: theme.css not found beside install.sh" >&2
  exit 1
fi
if [[ ! -f "$JS_SRC" ]]; then
  echo "error: motion.js not found beside install.sh" >&2
  exit 1
fi

mkdir -p "$TARGET_ROOT" "$CSS_DIR" "$(dirname -- "$LAUNCHER")"
SRC_STAMP="$(sha256sum "$SRC_APP/resources/app.asar" | awk '{print $1}')"
PATCH_STAMP="$(sha256sum "$SCRIPT_DIR/patch_app.py" | awk '{print $1}')"
STAMP_VALUE="$SRC_STAMP:$PATCH_STAMP"

CURRENT_STAMP="$(cat "$STAMP_FILE" 2>/dev/null || true)"

if [[ -x "$TARGET_APP/claude-desktop" && -f "$TARGET_APP/resources/app.asar" && -f "$STAMP_FILE" ]] && [[ "$CURRENT_STAMP" == "$SRC_STAMP" || "$CURRENT_STAMP" == "$SRC_STAMP:"* ]]; then
  if [[ "$CURRENT_STAMP" == "$STAMP_VALUE" ]]; then
    echo "Patched Claude Desktop copy is up to date: $TARGET_APP"
  else
    echo "Updating app.asar hook in $TARGET_APP ..."
    PATCHED_TMP="$TARGET_APP/resources/app.asar.theme-tmp"
    python3 "$SCRIPT_DIR/patch_app.py" "$SRC_APP/resources/app.asar" "$PATCHED_TMP"
    mv -f "$PATCHED_TMP" "$TARGET_APP/resources/app.asar"
    printf '%s\n' "$STAMP_VALUE" > "$STAMP_FILE"
  fi
else
  echo "Syncing Claude Desktop into $TARGET_APP ..."
  rm -rf "$TARGET_APP"
  cp -a --no-preserve=ownership "$SRC_APP" "$TARGET_APP"
  # Keep the setuid sandbox helper pointing at the packaged install.
  rm -f "$TARGET_APP/chrome-sandbox"
  ln -s "$SRC_APP/chrome-sandbox" "$TARGET_APP/chrome-sandbox"
  python3 "$SCRIPT_DIR/patch_app.py" "$SRC_APP/resources/app.asar" "$TARGET_APP/resources/app.asar"
  printf '%s\n' "$STAMP_VALUE" > "$STAMP_FILE"
fi

# Keep the live CSS / motion script copies synced with the repository source.
install -m 644 "$CSS_SRC" "$CSS_DEST"
install -m 644 "$JS_SRC" "$JS_DEST"
echo "Installed CSS: $CSS_DEST"
echo "Installed JS: $JS_DEST"

TARGET_BIN="$TARGET_APP/claude-desktop"
if [[ -e "$LAUNCHER" && "$(cat "$LAUNCHER" 2>/dev/null || true)" != *"$TARGET_BIN"* ]]; then
  if [[ ! -e "$LAUNCHER.pre-claude-theme.bak" ]]; then
    cp -p "$LAUNCHER" "$LAUNCHER.pre-claude-theme.bak"
  fi
fi

cat > "$LAUNCHER.tmp" <<EOF
#!/bin/bash
# Launcher for the theme-patched Claude Desktop copy (claude-desktop-claude).
# Mirrors /usr/bin/claude-desktop; extra flags may live in
# \$XDG_CONFIG_HOME/claude-desktop-flags.conf, one or more per line.
set -euo pipefail

TARGET_BIN="$TARGET_BIN"
flags=()
conf="\${XDG_CONFIG_HOME:-\${HOME:-}/.config}/claude-desktop-flags.conf"
if [[ -r \$conf ]]; then
  while IFS= read -r line || [[ -n \$line ]]; do
    line="\${line%%#*}"
    [[ -n \${line//[[:space:]]/} ]] || continue
    read -r -a words <<<"\$line"
    flags+=("\${words[@]}")
  done <"\$conf"
fi

platform=()
if [[ -n \${WAYLAND_DISPLAY:-} || \${XDG_SESSION_TYPE:-} == wayland ]]; then
  platform=(--ozone-platform=wayland)
  for f in "\${flags[@]}" "\$@"; do
    case \$f in
      --ozone-platform=* | --ozone-platform-hint=*) platform=() ;;
    esac
  done
fi

exec "\$TARGET_BIN" "\${platform[@]}" "\${flags[@]}" "\$@"
EOF
chmod 755 "$LAUNCHER.tmp"
mv "$LAUNCHER.tmp" "$LAUNCHER"
echo "Launcher: $LAUNCHER -> $TARGET_BIN"

echo "Done. Quit Claude completely and reopen it from the launcher/desktop icon."
