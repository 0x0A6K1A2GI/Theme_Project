#!/usr/bin/env python3
"""Build legacy Stylus userstyles from the standalone WebExtension repo.

The canonical web theme sources live in the sibling repository
`../claude-paper-webthemes` (override with CLAUDE_PAPER_EXTENSION_REPO).
This script only exports them as Stylus `.user.css` files and the backup JSON
for compatibility with existing Stylus installs. Run:

    python3 stylus/build.py
"""

from __future__ import annotations

import argparse
import importlib.util
import os
import json
import re
import sys
import uuid
from pathlib import Path

STYLUS_DIR = Path(__file__).resolve().parent
ROOT = STYLUS_DIR.parent
EXTENSION_DIR = Path(
    os.environ.get("CLAUDE_PAPER_EXTENSION_REPO", ROOT.parent / "claude-paper-webthemes")
).expanduser().resolve()
BACKUP_NAME = "claude-paper.stylus-backup.json"


def _load_extension_build():
    path = EXTENSION_DIR / "build.py"
    spec = importlib.util.spec_from_file_location("claude_paper_extension_build", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


extbuild = _load_extension_build()


def render_usercss(theme: dict) -> str:
    body = extbuild.render_theme_css(theme)
    stylus = theme["stylus"]
    kind = stylus["kind"]
    target = stylus["target"]
    return (
        "/* ==UserStyle==\n"
        f"@name           {theme['name']}\n"
        "@namespace      claude-paper\n"
        f"@version        {theme['version']}\n"
        f"@description    {theme['description']}\n"
        "@author         akagisan\n"
        "@preprocessor   default\n"
        "==/UserStyle== */\n\n"
        f'@-moz-document {kind}("{target}") {{\n'
        f"{body.rstrip()}\n"
        "}\n"
    )


def build_backup(styles: dict[str, str]) -> str:
    """Build a Stylus backup JSON (normal styles) for one-step import."""
    items = []
    for css in styles.values():
        name = re.search(r"(?m)^@name\s+(.+)$", css).group(1).strip()
        body = css[css.index("==/UserStyle== */") + len("==/UserStyle== */") :].strip()
        first_line, _, inner = body.partition("\n")
        match = re.fullmatch(
            r'@-moz-document\s+(domain|regexp)\("([^"]+)"\)\s*\{', first_line.strip()
        )
        if not match:
            raise RuntimeError(f"Unexpected @-moz-document header in {name!r}: {first_line!r}")
        inner = inner.rstrip()
        if not inner.endswith("}"):
            raise RuntimeError(f"Missing closing brace in {name!r}")
        code = inner[:-1].rstrip() + "\n"
        kind, target = match.groups()
        section = {
            "code": code,
            "urls": [],
            "urlPrefixes": [],
            "domains": [target] if kind == "domain" else [],
            "regexps": [target] if kind == "regexp" else [],
        }
        items.append(
            {
                "_id": str(uuid.uuid5(uuid.NAMESPACE_URL, f"claude-paper:{name}")),
                "name": name,
                "enabled": True,
                "sections": [section],
            }
        )
    return json.dumps(items, ensure_ascii=False, indent=2) + "\n"


def build() -> dict[Path, str]:
    registry = extbuild.load_registry()
    outputs: dict[Path, str] = {}
    rendered_styles: dict[str, str] = {}
    for theme in registry["themes"]:
        out_name = f"claude-paper-{theme['id']}.user.css"
        rendered = render_usercss(theme)
        rendered_styles[out_name] = rendered
        outputs[STYLUS_DIR / out_name] = rendered
    outputs[STYLUS_DIR / BACKUP_NAME] = build_backup(rendered_styles)
    return outputs


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="verify generated files are up to date without writing them",
    )
    args = parser.parse_args()

    outputs = build()
    stale: list[Path] = []
    for path, content in outputs.items():
        if args.check:
            existing = path.read_text(encoding="utf-8") if path.exists() else None
            if existing != content:
                stale.append(path)
        else:
            path.write_text(content, encoding="utf-8")
            print(f"wrote {path.relative_to(ROOT)}")

    if args.check:
        if stale:
            for path in stale:
                print(f"stale: {path.relative_to(ROOT)}", file=sys.stderr)
            return 1
        print("all Stylus userstyles are up to date")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
