#!/usr/bin/env python3
"""Inline t3code/src/<name>.css into t3code/<name>.json as the theme's "css" field.

Usage: ./build.py [name ...]      (default: every src/*.css that has a matching JSON)

The JSON is rewritten *in place* (same inode) so an existing hard link from
~/.t3/userdata/themes/<name>.json keeps pointing at the updated file.
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "src"


def minify(css: str) -> str:
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    css = re.sub(r"\s+", " ", css)
    css = re.sub(r"\s*([{};])\s*", r"\1 ", css)
    css = re.sub(r";\s*}", "; }", css)
    return css.strip()


def build(name: str) -> None:
    src = SRC / f"{name}.css"
    dst = HERE / f"{name}.json"
    theme = json.loads(dst.read_text(encoding="utf-8"))
    theme["css"] = minify(src.read_text(encoding="utf-8"))
    out = json.dumps(theme, ensure_ascii=False, indent=2) + "\n"
    with open(dst, "r+", encoding="utf-8") as fh:  # keep inode → keep hard links
        fh.seek(0)
        fh.write(out)
        fh.truncate()
    print(f"built {dst.relative_to(HERE.parent)} ({len(theme['css'])} chars of CSS)")


if __name__ == "__main__":
    names = sys.argv[1:] or sorted(
        p.stem for p in SRC.glob("*.css") if (HERE / f"{p.stem}.json").exists()
    )
    for n in names:
        build(n)
