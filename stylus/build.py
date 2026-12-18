#!/usr/bin/env python3
"""Build Stylus userstyles from src/*.css.

The palette, paper textures and component colors are extracted from
../firefox/userContent.css so the Stylus styles stay in sync with the
Firefox reader theme. Run this after changing the Firefox palette:

    python3 stylus/build.py
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import uuid
from pathlib import Path

STYLUS_DIR = Path(__file__).resolve().parent
ROOT = STYLUS_DIR.parent
FIREFOX_CONTENT = ROOT / "firefox" / "userContent.css"
SRC_DIR = STYLUS_DIR / "src"

# Web-only semantic colors (not used by the native app themes).
LIGHT_EXTRA = [
    "--claude-on-accent: #fffcf5;",
    "--claude-ok: #4f7a4a;",
    "--claude-ok-soft: rgba(79, 122, 74, 0.14);",
    "--claude-warn: #a8782a;",
    "--claude-warn-soft: rgba(168, 120, 42, 0.16);",
    "--claude-danger: #b4432f;",
    "--claude-danger-soft: rgba(180, 67, 47, 0.12);",
    "--claude-visited: #7c5a6b;",
    "--claude-pink: #c25b6a;",
    "--claude-pink-soft: rgba(194, 91, 106, 0.14);",
]
DARK_EXTRA = [
    "--claude-on-accent: #1e1b18;",
    "--claude-ok: #8fb385;",
    "--claude-ok-soft: rgba(143, 179, 133, 0.18);",
    "--claude-warn: #d6a85a;",
    "--claude-warn-soft: rgba(214, 168, 90, 0.2);",
    "--claude-danger: #e07962;",
    "--claude-danger-soft: rgba(224, 121, 98, 0.18);",
    "--claude-visited: #c4a7b9;",
    "--claude-pink: #d98c9a;",
    "--claude-pink-soft: rgba(217, 140, 154, 0.18);",
]

OUTPUTS = {
    "global.css": "claude-paper-global.user.css",
    "wikipedia.css": "claude-paper-wikipedia.user.css",
    "github.css": "claude-paper-github.user.css",
    "bilibili.css": "claude-paper-bilibili.user.css",
    "google.css": "claude-paper-google.user.css",
    "fonts.css": "claude-paper-fonts.user.css",
}
TOKENLESS = {"fonts.css"}
BACKUP_NAME = "claude-paper.stylus-backup.json"


def extract_firefox_vars(marker: str) -> list[str]:
    """Return the --claude-* declarations from the block starting at marker."""
    lines = FIREFOX_CONTENT.read_text(encoding="utf-8").splitlines()
    start = None
    for index, line in enumerate(lines):
        if line.strip() == marker:
            start = index + 1
            break
    if start is None:
        raise RuntimeError(f"Marker not found in {FIREFOX_CONTENT}: {marker!r}")

    declarations: list[str] = []
    for line in lines[start:]:
        if line.strip() == "}":
            break
        stripped = line.strip()
        if stripped.startswith("--claude-"):
            declarations.append(stripped)
    if not declarations:
        raise RuntimeError(f"No --claude-* declarations found after {marker!r}")
    return declarations


LIGHT_VARS = extract_firefox_vars(":root,") + LIGHT_EXTRA
DARK_VARS = extract_firefox_vars("body.dark {") + DARK_EXTRA


def decls(variables: list[str], pad: int) -> str:
    return "\n".join(" " * pad + line for line in variables)


def indent(text: str, spaces: int) -> str:
    prefix = " " * spaces
    return "\n".join(prefix + line if line else "" for line in text.splitlines())


def global_tokens() -> str:
    return (
        ":root {\n"
        + decls(LIGHT_VARS, 2)
        + "\n}\n\n"
        "@media (prefers-color-scheme: dark) {\n"
        "  :root {\n"
        + decls(DARK_VARS, 4)
        + "\n  }\n}\n"
    )


def wikipedia_tokens(base: int) -> str:
    css = (
        ":root {\n"
        + decls(LIGHT_VARS, 2)
        + "\n}\n\n"
        "html.skin-theme-clientpref-night {\n"
        + decls(DARK_VARS, 2)
        + "\n}\n\n"
        "@media (prefers-color-scheme: dark) {\n"
        "  html.skin-theme-clientpref-os {\n"
        + decls(DARK_VARS, 4)
        + "\n  }\n\n"
        "  :root:not(.skin-theme-clientpref-day):not(.skin-theme-clientpref-night) {\n"
        + decls(DARK_VARS, 4)
        + "\n  }\n}\n"
    )
    return indent(css, base)


def github_tokens(base: int) -> str:
    css = (
        ":root,\n"
        "html[data-color-mode=\"light\"],\n"
        "html[data-color-mode=\"auto\"] {\n"
        + decls(LIGHT_VARS, 2)
        + "\n}\n\n"
        "html[data-color-mode=\"dark\"] {\n"
        + decls(DARK_VARS, 2)
        + "\n}\n\n"
        "@media (prefers-color-scheme: dark) {\n"
        "  html[data-color-mode=\"auto\"],\n"
        "  html:not([data-color-mode]) {\n"
        + decls(DARK_VARS, 4)
        + "\n  }\n}\n"
    )
    return indent(css, base)


def bilibili_tokens(base: int) -> str:
    css = (
        ":root,\n"
        "html.bili_light {\n"
        + decls(LIGHT_VARS, 2)
        + "\n}\n\n"
        "html.bili_dark {\n"
        + decls(DARK_VARS, 2)
        + "\n}\n\n"
        "@media (prefers-color-scheme: dark) {\n"
        "  html:not(.bili_light) {\n"
        + decls(DARK_VARS, 4)
        + "\n  }\n}\n"
    )
    return indent(css, base)


def build() -> dict[Path, str]:
    outputs: dict[Path, str] = {}
    for src_name, out_name in OUTPUTS.items():
        src_path = SRC_DIR / src_name
        template = src_path.read_text(encoding="utf-8")
        marker = "/* @@TOKENS@@ */"
        if src_name in TOKENLESS:
            if marker in template:
                raise RuntimeError(f"{src_path} should not contain {marker}")
            rendered = template
        else:
            if template.count(marker) != 1:
                raise RuntimeError(f"{src_path} must contain exactly one {marker}")

            if src_name == "global.css":
                tokens = global_tokens()
            elif src_name == "wikipedia.css":
                tokens = wikipedia_tokens(2)
            elif src_name == "github.css":
                tokens = github_tokens(2)
            elif src_name == "bilibili.css":
                tokens = bilibili_tokens(2)
            elif src_name == "google.css":
                tokens = indent(global_tokens(), 2)
            else:
                raise RuntimeError(f"No token builder configured for {src_name}")

            rendered = template.replace(marker, tokens.rstrip("\n"))
        outputs[STYLUS_DIR / out_name] = rendered

    outputs[STYLUS_DIR / BACKUP_NAME] = build_backup(
        {name: outputs[STYLUS_DIR / name] for name in OUTPUTS.values()}
    )
    return outputs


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
