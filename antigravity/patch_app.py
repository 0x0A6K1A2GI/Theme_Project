#!/usr/bin/env python3
"""Patch an Antigravity app.asar so every Hub window injects the Claude theme CSS.

The patch only appends a small dom-ready hook to dist/utils.js inside app.asar:
it reads ~/.config/antigravity-claude/theme.css (or $AGY_CLAUDE_THEME_CSS) and
calls webContents.insertCSS(..., { cssOrigin: 'user' }) on each Hub window.

Usage: patch_app.py <source app.asar> <output app.asar>
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import stat
import struct
import subprocess
import sys
import tempfile

ANCHOR = "    hubContents.on('will-navigate', guardExternalNavigation);\n"
MARKER = "// >>> agy-claude-theme >>>"

HOOK = """    // >>> agy-claude-theme >>>
    try {
        const __agyClaudeThemePath = process.env.AGY_CLAUDE_THEME_CSS || path_1.default.join(require("os").homedir(), ".config", "antigravity-claude", "theme.css");
        const __agyClaudeInjectTheme = () => {
            try {
                const __agyClaudeCss = fs.readFileSync(__agyClaudeThemePath, "utf8");
                if (__agyClaudeCss && !hubContents.isDestroyed?.()) {
                    void Promise.resolve(hubContents.insertCSS(__agyClaudeCss, { cssOrigin: "user" })).catch(() => undefined);
                }
            }
            catch { }
        };
        hubContents.on("dom-ready", __agyClaudeInjectTheme);
    }
    catch { }
    // <<< agy-claude-theme <<<
"""


def read_asar(path: str):
    with open(path, "rb") as f:
        data = f.read()
    if len(data) < 16:
        raise SystemExit(f"not an asar archive: {path}")
    json_len = struct.unpack_from("<I", data, 12)[0]
    header_json = data[16:16 + json_len].decode("utf-8")
    header = json.loads(header_json)
    header_pickle_len = struct.unpack_from("<I", data, 4)[0]
    base = 8 + header_pickle_len
    # Sanity check the layout.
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


def patch_utils(utils_text: str) -> str:
    if MARKER in utils_text:
        raise SystemExit("utils.js is already patched")
    if utils_text.count(ANCHOR) != 1:
        raise SystemExit("could not find a unique injection anchor in dist/utils.js")
    patched = utils_text.replace(ANCHOR, ANCHOR + HOOK, 1)
    if MARKER not in patched:
        raise SystemExit("internal error: marker missing after patch")
    node = shutil.which("node")
    if node:
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as tmp:
            tmp.write(patched)
            tmp_path = tmp.name
        try:
            res = subprocess.run([node, "--check", tmp_path], capture_output=True, text=True)
            if res.returncode != 0:
                raise SystemExit(f"node --check failed on patched utils.js:\n{res.stderr}")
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
    utils_path = ("dist", "utils.js")
    utils_entry = next((node for path, node in leaves if path == utils_path), None)
    if utils_entry is None:
        raise SystemExit("dist/utils.js not found in app.asar")

    old_offset = base + int(utils_entry["offset"])
    old_blob = archive[old_offset:old_offset + int(utils_entry["size"])]
    patched_blob = patch_utils(old_blob.decode("utf-8")).encode("utf-8")
    utils_entry["size"] = len(patched_blob)
    utils_entry["integrity"] = sha256_integrity(patched_blob)

    # Re-pack every packed entry, keeping the original data order.
    packed = []
    for path, node in leaves:
        if node.get("unpacked"):
            continue
        old_off = base + int(node["offset"])
        size = int(node["size"])
        if path == utils_path:
            blob = patched_blob
        else:
            blob = archive[old_off:old_off + size]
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
