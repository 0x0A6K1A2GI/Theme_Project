#!/usr/bin/env python3
"""Build the Claude 暖纸 WebExtension and its theme bundle.

Sources:
  themes.json          extension metadata + theme registry (name, match, token mode)
  themes/<id>.css      plain CSS per theme (with /* @@TOKENS@@ */ when tokenized)
  src/                 manifest template, background/content/shared JS, popup, icons

The palette/paper textures are extracted from ../firefox/userContent.css.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import zipfile
from pathlib import Path

EXT_DIR = Path(__file__).resolve().parent
ROOT = EXT_DIR.parent
FIREFOX_CONTENT = ROOT / "firefox" / "userContent.css"
THEMES_JSON = EXT_DIR / "themes.json"
THEMES_DIR = EXT_DIR / "themes"
SRC_DIR = EXT_DIR / "src"
DIST_DIR = EXT_DIR / "dist"
MANIFEST_TEMPLATE = SRC_DIR / "manifest.template.json"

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


def _tokens_global() -> str:
    return (
        ":root {\n"
        + decls(LIGHT_VARS, 2)
        + "\n}\n\n"
        "@media (prefers-color-scheme: dark) {\n"
        "  :root {\n"
        + decls(DARK_VARS, 4)
        + "\n  }\n}\n"
    )


def _tokens_wikipedia() -> str:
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
    return indent(css, 2)


def _tokens_github() -> str:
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
    return indent(css, 2)


def _tokens_bilibili() -> str:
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
    return indent(css, 2)


def _tokens_google() -> str:
    return indent(_tokens_global(), 2)


TOKEN_BUILDERS = {
    "global": _tokens_global,
    "wikipedia": _tokens_wikipedia,
    "github": _tokens_github,
    "bilibili": _tokens_bilibili,
    "google": _tokens_google,
}


def load_registry() -> dict:
    return json.loads(THEMES_JSON.read_text(encoding="utf-8"))


def render_theme_css(theme: dict) -> str:
    """Return plain CSS for a theme (tokens injected if tokenized)."""
    css_path = THEMES_DIR / f"{theme['id']}.css"
    body = css_path.read_text(encoding="utf-8")
    token_mode = theme.get("tokens")
    marker = "/* @@TOKENS@@ */"
    if token_mode:
        if token_mode not in TOKEN_BUILDERS:
            raise RuntimeError(f"Unknown token mode {token_mode!r} for {theme['id']}")
        if body.count(marker) != 1:
            raise RuntimeError(f"{css_path} must contain exactly one {marker}")
        tokens = TOKEN_BUILDERS[token_mode]().rstrip("\n")
        body = body.replace(marker, tokens)
    elif marker in body:
        raise RuntimeError(f"{css_path} contains {marker} but has no token mode")
    return body


def make_themes_payload(registry: dict) -> dict:
    themes = []
    for theme in registry["themes"]:
        css = render_theme_css(theme)
        themes.append(
            {
                "id": theme["id"],
                "name": theme["name"],
                "shortName": theme.get("shortName", theme["name"]),
                "description": theme.get("description", ""),
                "version": theme.get("version", ""),
                "defaultEnabled": bool(theme.get("defaultEnabled", True)),
                "kind": "color" if theme.get("tokens") else "fonts",
                "match": theme["match"],
                "css": css,
            }
        )
    meta = registry["extension"]
    return {
        "name": meta["name"],
        "version": meta["version"],
        "description": meta.get("description", ""),
        "themes": themes,
    }


def render_manifest(registry: dict) -> str:
    meta = registry["extension"]
    template = MANIFEST_TEMPLATE.read_text(encoding="utf-8")
    return (
        template.replace("__NAME__", meta["name"])
        .replace("__VERSION__", meta["version"])
        .replace("__DESCRIPTION__", meta.get("description", ""))
        .replace("__ID__", meta["id"])
    )


def build_files(registry: dict) -> dict[str, bytes]:
    """Return all non-XPI dist files as relative path -> bytes."""
    payload = make_themes_payload(registry)
    files: dict[str, bytes] = {}
    files["manifest.json"] = render_manifest(registry).encode("utf-8")
    files["generated/themes.js"] = (
        "/* generated by extension/build.py — do not edit */\n"
        "globalThis.CLAUDE_PAPER_THEMES = "
        + json.dumps(payload, ensure_ascii=False, indent=2)
        + ";\n"
    ).encode("utf-8")
    for theme in payload["themes"]:
        files[f"themes/{theme['id']}.css"] = theme["css"].encode("utf-8")
    for src_path in sorted(SRC_DIR.rglob("*")):
        if not src_path.is_file():
            continue
        rel = src_path.relative_to(SRC_DIR).as_posix()
        if rel == "manifest.template.json":
            continue
        files[f"src/{rel}"] = src_path.read_bytes()
    return files


def write_dist(files: dict[str, bytes], version: str, make_zip: bool = True) -> Path | None:
    if DIST_DIR.exists():
        shutil.rmtree(DIST_DIR)
    for rel, data in files.items():
        target = DIST_DIR / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    xpi_path = None
    if make_zip:
        xpi_path = DIST_DIR / f"claude-paper-webthemes-{version}.xpi"
        with zipfile.ZipFile(xpi_path, "w", zipfile.ZIP_DEFLATED) as archive:
            for rel in sorted(files):
                archive.writestr(rel, files[rel])
    return xpi_path


def check_dist(files: dict[str, bytes]) -> list[str]:
    stale: list[str] = []
    expected = set(files)
    for rel in sorted(expected):
        path = DIST_DIR / rel
        if not path.exists() or path.read_bytes() != files[rel]:
            stale.append(rel)
    if DIST_DIR.exists():
        actual = {
            p.relative_to(DIST_DIR).as_posix()
            for p in DIST_DIR.rglob("*")
            if p.is_file() and not p.name.endswith(".xpi")
        }
        stale.extend(sorted(actual - expected))
    return stale


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify dist is up to date")
    parser.add_argument("--no-zip", action="store_true", help="skip packaging the XPI")
    args = parser.parse_args()

    registry = load_registry()
    files = build_files(registry)
    version = registry["extension"]["version"]
    if args.check:
        stale = check_dist(files)
        if stale:
            for rel in sorted(set(stale)):
                print(f"stale: {rel}", file=sys.stderr)
            return 1
        print("extension dist is up to date")
        return 0

    xpi = write_dist(files, version, make_zip=not args.no_zip)
    print(f"wrote {DIST_DIR.relative_to(ROOT)}/ ({len(files)} files)")
    if xpi:
        print(f"wrote {xpi.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
