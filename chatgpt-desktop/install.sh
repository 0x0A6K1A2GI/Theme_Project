#!/usr/bin/env bash
# Build a user-local, theme-patched copy of ChatGPT Desktop (Codex shell) and
# point the `chatgpt` launcher at it.
#
# Usage: ./install.sh
# Optional env overrides:
#   CHATGPT_DESKTOP_SRC_APP=/usr/lib/chatgpt
#   CHATGPT_DESKTOP_TARGET_ROOT=$HOME/.local/opt/chatgpt-desktop-claude
#   CHATGPT_DESKTOP_LAUNCHER=$HOME/.local/bin/chatgpt
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
SRC_APP="${CHATGPT_DESKTOP_SRC_APP:-/usr/lib/chatgpt}"
TARGET_ROOT="${CHATGPT_DESKTOP_TARGET_ROOT:-$HOME/.local/opt/chatgpt-desktop-claude}"
TARGET_APP="$TARGET_ROOT/chatgpt"
STAMP_FILE="$TARGET_ROOT/.source-asar.sha256"
CSS_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/chatgpt-desktop-claude"
CSS_DEST="$CSS_DIR/theme.css"
LAUNCHER="${CHATGPT_DESKTOP_LAUNCHER:-$HOME/.local/bin/chatgpt}"

if [[ ! -x "$SRC_APP/ChatGPT" || ! -f "$SRC_APP/resources/app.asar" ]]; then
  echo "error: ChatGPT Desktop not found at $SRC_APP" >&2
  exit 1
fi
if [[ ! -f "$SCRIPT_DIR/theme.css" ]]; then
  echo "error: theme.css not found beside install.sh" >&2
  exit 1
fi

mkdir -p "$TARGET_ROOT" "$CSS_DIR" "$(dirname -- "$LAUNCHER")"
SRC_STAMP="$(sha256sum "$SRC_APP/resources/app.asar" | awk '{print $1}')"

if [[ ! -x "$TARGET_APP/ChatGPT" || ! -f "$TARGET_APP/resources/app.asar" || ! -f "$STAMP_FILE" || "$(cat "$STAMP_FILE" 2>/dev/null || true)" != "$SRC_STAMP" ]]; then
  echo "Syncing ChatGPT Desktop into $TARGET_APP ..."
  rm -rf "$TARGET_APP"
  cp -a --no-preserve=ownership "$SRC_APP" "$TARGET_APP"
  python3 "$SCRIPT_DIR/patch_app.py" "$SRC_APP/resources/app.asar" "$TARGET_APP/resources/app.asar"
  printf '%s\n' "$SRC_STAMP" > "$STAMP_FILE"
else
  echo "Patched ChatGPT Desktop copy is up to date: $TARGET_APP"
fi

# Keep the live CSS copy synced with the repository source.
install -m 644 "$SCRIPT_DIR/theme.css" "$CSS_DEST"
echo "Installed CSS: $CSS_DEST"

# The patched copy's codex-launcher resolves its own directory, reads
# ~/.config/chatgpt-flags.conf and execs the ChatGPT binary beside it.
LAUNCHER_TARGET="$TARGET_APP/codex-launcher"
if [[ -L "$LAUNCHER" && "$(readlink "$LAUNCHER" 2>/dev/null || true)" == "$LAUNCHER_TARGET" ]]; then
  echo "Launcher already points at the patched copy: $LAUNCHER"
else
  if [[ -e "$LAUNCHER" || -L "$LAUNCHER" ]]; then
    if [[ ! -e "$LAUNCHER.pre-claude-theme.bak" ]]; then
      cp -p "$LAUNCHER" "$LAUNCHER.pre-claude-theme.bak" 2>/dev/null || true
    fi
    rm -f "$LAUNCHER"
  fi
  ln -s "$LAUNCHER_TARGET" "$LAUNCHER"
  echo "Launcher: $LAUNCHER -> $LAUNCHER_TARGET"
fi

echo "Done. Quit ChatGPT completely and reopen it from the launcher/desktop icon."
