#!/usr/bin/env python3
"""Patch a Claude Desktop app.asar so every window injects the Claude theme.

The patch appends a small hook to .vite/build/index.js inside app.asar. It reads
~/.config/claude-desktop-claude/theme.css (or $CLAUDE_DESKTOP_THEME_CSS) and
~/.config/claude-desktop-claude/motion.js (or $CLAUDE_DESKTOP_THEME_JS), then
injects the CSS with webContents.insertCSS(..., { cssOrigin: 'user' }) and runs
the motion script with webContents.executeJavaScript on every dom-ready of
every BrowserWindow.

Usage: patch_app.py <source app.asar> <output app.asar>
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile

TARGET_PATH = (".vite", "build", "index.js")
MARKER = "// >>> claude-desktop-claude-theme >>>"

HOOK = r"""
// >>> claude-desktop-claude-theme >>>
try {
  (() => {
    const fs = require("node:fs");
    const os = require("node:os");
    const path = require("node:path");
    const { app } = require("electron");
    const configDir = process.env.XDG_CONFIG_HOME || path.join(os.homedir(), ".config");
    const cssPath = process.env.CLAUDE_DESKTOP_THEME_CSS ||
      path.join(configDir, "claude-desktop-claude", "theme.css");
    const jsPath = process.env.CLAUDE_DESKTOP_THEME_JS ||
      path.join(configDir, "claude-desktop-claude", "motion.js");
    const inject = (contents) => {
      try {
        if (contents.isDestroyed()) return;
        const css = fs.readFileSync(cssPath, "utf8");
        if (css) void Promise.resolve(contents.insertCSS(css, { cssOrigin: "user" })).catch(() => {});
      } catch {}
      try {
        if (contents.isDestroyed()) return;
        const js = fs.readFileSync(jsPath, "utf8");
        if (js) void Promise.resolve(contents.executeJavaScript(js)).catch(() => {});
      } catch {}
    };
    app.on("web-contents-created", (_event, contents) => {
      try {
        if (contents.getType() !== "window") return;
        contents.on("dom-ready", () => inject(contents));
      } catch {}
    });
  })();
} catch {}
// <<< claude-desktop-claude-theme <<<
"""


def read_asar(path: str):
    with open(path, "rb") as f:
        data = f.read()
    if len(data) < 16:
        raise SystemExit(f"not an asar archive: {path}")
    header_pickle_len = struct.unpack_from("<I", data, 4)[0]
    json_len = struct.unpack_from("<I", data, 12)[0]
    header = json.loads(data[16:16 + json_len].decode("utf-8"))
    base = 8 + header_pickle_len
    if base > len(data):
        raise SystemExit("invalid asar header offset")
    return header, data, base


def iter_leaves(node: dict, prefix: tuple[str, ...] = ()):
    for name, child in node.get("files", {}).items():
        path = prefix + (name,)
        if "files" in child:
            yield from iter_leaves(child, path)
        else:
            yield path, child


def sha256_integrity(blob: bytes) -> dict:
    block_size = 4 * 1024 * 1024
    blocks = [
        hashlib.sha256(blob[i:i + block_size]).hexdigest()
        for i in range(0, len(blob), block_size)
    ] or [hashlib.sha256(b"").hexdigest()]
    return {
        "algorithm": "SHA256",
        "hash": hashlib.sha256(blob).hexdigest(),
        "blockSize": block_size,
        "blocks": blocks,
    }


def patch_entry(text: str) -> str:
    if MARKER in text:
        raise SystemExit("app.asar is already patched")
    patched = text + HOOK
    node = shutil.which("node")
    if node:
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as tmp:
            tmp.write(patched)
            tmp_path = tmp.name
        try:
            res = subprocess.run([node, "--check", tmp_path], capture_output=True, text=True)
            if res.returncode != 0:
                raise SystemExit(f"node --check failed on patched index.js:\n{res.stderr}")
        finally:
            os.unlink(tmp_path)
    return patched


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__, file=sys.stderr)
        return 2
    src, dst = sys.argv[1], sys.argv[2]
    header, archive, base = read_asar(src)

    leaves = list(iter_leaves(header))
    entry = next((node for path, node in leaves if path == TARGET_PATH), None)
    if entry is None:
        raise SystemExit(".vite/build/index.js not found in app.asar")

    old_offset = base + int(entry["offset"])
    old_blob = archive[old_offset:old_offset + int(entry["size"])]
    patched_blob = patch_entry(old_blob.decode("utf-8")).encode("utf-8")
    entry["size"] = len(patched_blob)
    entry["integrity"] = sha256_integrity(patched_blob)

    # Re-pack every packed entry, keeping the original data order.
    packed = []
    for path, node in leaves:
        if node.get("unpacked"):
            continue
        old_off = base + int(node["offset"])
        size = int(node["size"])
        blob = patched_blob if path == TARGET_PATH else archive[old_off:old_off + size]
        packed.append((int(node["offset"]), node, blob))
    packed.sort(key=lambda item: item[0])

    chunks = []
    cursor = 0
    for _, node, blob in packed:
        node["offset"] = str(cursor)
        chunks.append(blob)
        cursor += len(blob)

    header_json = json.dumps(header, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    pad = (-len(header_json)) % 4
    pickle_len = 8 + len(header_json) + pad
    prefix = (
        struct.pack("<I", 4)
        + struct.pack("<I", pickle_len)
        + struct.pack("<I", pickle_len - 4)
        + struct.pack("<I", len(header_json))
        + header_json
        + b"\x00" * pad
    )
    dst = os.path.abspath(dst)
    tmp_dst = dst + ".tmp"
    with open(tmp_dst, "wb") as out:
        out.write(prefix)
        for blob in chunks:
            out.write(blob)
    os.replace(tmp_dst, dst)
    os.chmod(dst, 0o644)
    print(f"patched {dst} ({os.path.getsize(dst)} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
