#!/usr/bin/env python3
"""Install/update the Claude · 暖纸 Stylus styles in Firefox automatically.

How it works:
1. rebuilds the `.user.css` files and the Stylus backup JSON with build.py;
2. starts a throw-away headless Firefox with a fresh profile and uses
   IndexedDB there to serialize the style objects exactly as Firefox does;
3. copies the resulting (Snappy-compressed) object rows into the Stylus
   `stylish` IndexedDB database of the real Firefox profile, replacing only
   styles whose names match our theme and keeping any other user styles.

Firefox must be closed while the profile database is written; the script
waits up to --wait seconds for the profile lock to disappear if asked.
"""

from __future__ import annotations

import argparse
import configparser
import http.server
import json
import os
import re
import shutil
import signal
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

STYLUS_DIR = Path(__file__).resolve().parent
BACKUP_FILE = STYLUS_DIR / "claude-paper.stylus-backup.json"
THEME_PREFIX = "Claude · 暖纸 — "


# ---------------------------------------------------------------------------
# Snappy (raw block format) decompression — used only to identify our rows.
# Firefox compresses IndexedDB object_data with Snappy.
# ---------------------------------------------------------------------------

def snappy_decompress(data: bytes) -> bytes:
    def read_varint(pos: int) -> tuple[int, int]:
        result = 0
        shift = 0
        while True:
            if pos >= len(data):
                raise ValueError("truncated snappy varint")
            byte = data[pos]
            pos += 1
            result |= (byte & 0x7F) << shift
            if not byte & 0x80:
                return result, pos
            shift += 7

    expected, pos = read_varint(0)
    out = bytearray()
    while pos < len(data):
        tag = data[pos]
        pos += 1
        kind = tag & 0x03
        if kind == 0:
            length = tag >> 2
            if length < 60:
                length += 1
            else:
                extra = length - 59
                length = int.from_bytes(data[pos : pos + extra], "little") + 1
                pos += extra
            out.extend(data[pos : pos + length])
            pos += length
        else:
            if kind == 1:
                length = 4 + ((tag >> 2) & 0x07)
                offset = ((tag >> 5) << 8) | data[pos]
                pos += 1
            elif kind == 2:
                length = 1 + (tag >> 2)
                offset = int.from_bytes(data[pos : pos + 2], "little")
                pos += 2
            else:
                length = 1 + (tag >> 2)
                offset = int.from_bytes(data[pos : pos + 4], "little")
                pos += 4
            if offset <= 0 or offset > len(out):
                raise ValueError("invalid snappy copy offset")
            start = len(out) - offset
            for i in range(length):
                out.append(out[start + (i % offset)] if offset > 0 else 0)
    if len(out) != expected:
        raise ValueError(f"snappy length mismatch: {len(out)} != {expected}")
    return bytes(out)


# ---------------------------------------------------------------------------
# Firefox profile / Stylus DB discovery
# ---------------------------------------------------------------------------

def profile_dirs() -> list[Path]:
    result: list[Path] = []
    bases = [Path.home() / ".config" / "mozilla" / "firefox", Path.home() / ".mozilla" / "firefox"]
    for base in bases:
        ini = base / "profiles.ini"
        if not ini.is_file():
            continue
        parser = configparser.RawConfigParser()
        parser.read(ini, encoding="utf-8")
        for section in parser.sections():
            if not parser.has_option(section, "Path"):
                continue
            raw = parser.get(section, "Path")
            relative = parser.get(section, "IsRelative", fallback="1") != "0"
            path = (base / raw) if relative else Path(raw)
            if path.is_dir() and path not in result:
                result.append(path)
    return result


def _open_immutable(path: Path) -> sqlite3.Connection:
    return sqlite3.connect(f"file:{path}?mode=ro&immutable=1", uri=True)


def find_stylus_database(profile: Path) -> Path | None:
    storage = profile / "storage" / "default"
    if not storage.is_dir():
        return None
    for ext_dir in sorted(storage.glob("moz-extension+++*")):
        idb = ext_dir / "idb"
        if not idb.is_dir():
            continue
        for db_path in sorted(idb.glob("*.sqlite")):
            try:
                con = _open_immutable(db_path)
                rows = con.execute("SELECT name, origin FROM database").fetchall()
                if not any(name == "stylish" and str(origin).startswith("moz-extension://") for name, origin in rows):
                    con.close()
                    continue
                stores = con.execute("SELECT name FROM object_store").fetchall()
                con.close()
                if any(name == "styles" for (name,) in stores):
                    return db_path
            except sqlite3.Error:
                continue
    return None


def find_profile(profile_arg: str | None) -> tuple[Path, Path]:
    if profile_arg:
        profile = Path(profile_arg).expanduser().resolve()
        if not profile.is_dir():
            raise SystemExit(f"Firefox profile 不存在：{profile}")
        db_path = find_stylus_database(profile)
        if not db_path:
            raise SystemExit(f"在该 profile 里找不到 Stylus 的 stylish 数据库：{profile}")
        return profile, db_path

    matches: list[tuple[Path, Path]] = []
    for profile in profile_dirs():
        db_path = find_stylus_database(profile)
        if db_path:
            matches.append((profile, db_path))

    if not matches:
        raise SystemExit(
            "找不到带 Stylus 的 Firefox profile。\n"
            "请确认已安装 Stylus，或用 --profile 指定 profile 目录。"
        )
    if len(matches) > 1:
        lines = "\n".join(f"  {profile}" for profile, _ in matches)
        raise SystemExit(f"找到多个带 Stylus 的 profile，请用 --profile 指定：\n{lines}")
    return matches[0]


def locked_by_pid(profile: Path) -> int | None:
    lock = profile / "lock"
    target = None
    if lock.is_symlink():
        try:
            target = os.readlink(lock)
        except OSError:
            target = None
    elif lock.exists():
        try:
            target = lock.read_text().strip()
        except OSError:
            target = None
    if not target:
        return None
    match = re.search(r"\+(\d+)$", target) or re.search(r"(\d+)$", target)
    if not match:
        return None
    pid = int(match.group(1))
    proc = Path(f"/proc/{pid}")
    if not proc.exists():
        return None
    try:
        cmdline = proc.joinpath("cmdline").read_bytes().lower()
    except OSError:
        cmdline = b""
    if b"firefox" in cmdline:
        return pid
    return None


def wait_until_unlocked(profile: Path, wait_seconds: float) -> int | None:
    pid = locked_by_pid(profile)
    if pid is None or wait_seconds <= 0:
        return pid
    deadline = time.monotonic() + wait_seconds
    while time.monotonic() < deadline:
        time.sleep(0.5)
        pid = locked_by_pid(profile)
        if pid is None:
            return None
    return pid


# ---------------------------------------------------------------------------
# IndexedDB row generation with a throw-away headless Firefox
# ---------------------------------------------------------------------------

class _WriterHandler(http.server.BaseHTTPRequestHandler):
    html = b""
    done: threading.Event
    state: dict

    def do_GET(self) -> None:  # noqa: N802
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(self.html)))
        self.end_headers()
        self.wfile.write(self.html)

    def do_POST(self) -> None:  # noqa: N802
        length = int(self.headers.get("Content-Length", "0") or 0)
        body = self.rfile.read(length).decode("utf-8", "replace")
        if self.path == "/done":
            self.state["done"] = True
        elif self.path == "/error":
            self.state["error"] = body
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"ok")
        self.done.set()

    def log_message(self, *args) -> None:
        pass


def find_firefox(firefox_arg: str | None) -> str:
    candidates = [firefox_arg] if firefox_arg else []
    candidates += [
        shutil.which("firefox"),
        "/usr/lib/firefox/firefox",
        "/usr/lib64/firefox/firefox",
        "/usr/bin/firefox",
    ]
    for candidate in candidates:
        if candidate and Path(candidate).exists():
            return candidate
    raise SystemExit("找不到 firefox 可执行文件，可用 --firefox 指定。")


def _find_idb_db_in_profile(profile: Path) -> Path:
    storage = profile / "storage" / "default"
    for db_path in sorted(storage.glob("http+++127.0.0.1+*/idb/*.sqlite")):
        try:
            con = sqlite3.connect(db_path)
            rows = con.execute("SELECT name FROM database").fetchall()
            con.close()
            if any(name == "stylish" for (name,) in rows):
                return db_path
        except sqlite3.Error:
            continue
    raise RuntimeError("headless Firefox 没有生成 stylish IndexedDB")


def generate_idb_rows(styles: list[dict], firefox: str) -> list[tuple[bytes, bytes]]:
    """Serialize style objects through a real Firefox IndexedDB and return rows."""
    payload = json.dumps(styles, ensure_ascii=False).replace("</", "<\\/")
    html = (
        "<!doctype html><meta charset='utf-8'><script>\n"
        f"const styles = {payload};\n"
        "const req = indexedDB.open('stylish', 2);\n"
        "req.onupgradeneeded = e => { const db = e.target.result; "
        "if (!db.objectStoreNames.contains('styles')) "
        "db.createObjectStore('styles', {keyPath: 'id', autoIncrement: true}); };\n"
        "req.onerror = () => fetch('/error', {method: 'POST', body: String(req.error)});\n"
        "req.onsuccess = () => {\n"
        "  const db = req.result;\n"
        "  const tx = db.transaction('styles', 'readwrite');\n"
        "  const os = tx.objectStore('styles');\n"
        "  for (const s of styles) os.put(s);\n"
        "  tx.oncomplete = () => { db.close(); fetch('/done', {method: 'POST', body: 'ok'}); };\n"
        "  tx.onerror = () => fetch('/error', {method: 'POST', body: String(tx.error)});\n"
        "};\n"
        "</script>"
    ).encode("utf-8")

    done = threading.Event()
    state = {"done": False, "error": None}
    handler = type(
        "WriterHandler",
        (_WriterHandler,),
        {"html": html, "done": done, "state": state},
    )
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    server.daemon_threads = True
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    profile = Path(tempfile.mkdtemp(prefix="claude-paper-stylus-"))
    (profile / "user.js").write_text(
        'user_pref("browser.shell.checkDefaultBrowser", false);\n'
        'user_pref("browser.startup.homepage_override.mstone", "ignore");\n'
        'user_pref("browser.aboutwelcome.enabled", false);\n'
        'user_pref("datareporting.policy.dataSubmissionEnabled", false);\n'
        'user_pref("app.update.enabled", false);\n'
        'user_pref("toolkit.telemetry.enabled", false);\n',
        encoding="utf-8",
    )
    log_path = profile / "firefox.log"
    log_file = log_path.open("wb")
    proc = subprocess.Popen(
        [
            firefox,
            "--headless",
            "--no-remote",
            "--profile",
            str(profile),
            f"http://127.0.0.1:{port}/writer.html",
        ],
        stdout=log_file,
        stderr=subprocess.STDOUT,
        start_new_session=True,
    )
    try:
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline and not state["done"] and not state["error"]:
            if done.wait(0.2):
                break
            if proc.poll() is not None:
                break
        if not state["done"]:
            detail = ""
            try:
                detail = log_path.read_text(encoding="utf-8", errors="replace")[-2000:]
            except OSError:
                pass
            raise RuntimeError(
                f"headless Firefox 写入 IndexedDB 失败：{state['error'] or detail or 'timeout'}"
            )
        time.sleep(0.3)
    finally:
        try:
            os.killpg(proc.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.wait(timeout=5)
        log_file.close()
        server.shutdown()
        server.server_close()

    try:
        db_path = _find_idb_db_in_profile(profile)
        con = sqlite3.connect(db_path)
        store_id = con.execute(
            "SELECT id FROM object_store WHERE name = 'styles'"
        ).fetchone()
        if not store_id:
            raise RuntimeError("临时 Firefox 的 IndexedDB 中没有 styles store")
        rows = con.execute(
            "SELECT key, data FROM object_data WHERE object_store_id = ?",
            (store_id[0],),
        ).fetchall()
        con.close()
        if len(rows) != len(styles):
            raise RuntimeError(f"临时 Firefox 只写入了 {len(rows)}/{len(styles)} 个样式")
        return rows
    finally:
        shutil.rmtree(profile, ignore_errors=True)


# ---------------------------------------------------------------------------
# Patch the real profile's Stylus database
# ---------------------------------------------------------------------------

def read_firefox_seq(conn: sqlite3.Connection, store_id: int) -> int:
    row = conn.execute(
        "SELECT auto_increment FROM object_store WHERE id = ?", (store_id,)
    ).fetchone()
    return max(int(row[0] or 0), 1) if row else 1


def row_theme_names(data: bytes, theme_names: set[str]) -> list[str]:
    try:
        raw = snappy_decompress(data)
    except Exception:
        return []
    matched = []
    for name in theme_names:
        if name.encode("utf-16le") in raw or name.encode("utf-8") in raw:
            matched.append(name)
    return matched


def backup_db_files(db_path: Path) -> Path:
    cache_root = Path.home() / ".cache" / "claude-paper-stylus"
    backup_dir = cache_root / time.strftime("backup-%Y%m%d-%H%M%S")
    backup_dir.mkdir(parents=True, exist_ok=True)
    for suffix in ("", "-wal", "-shm"):
        src = db_path.with_name(db_path.name + suffix)
        if src.exists() and (suffix != "-shm"):
            shutil.copy2(src, backup_dir / src.name)
    return backup_dir


def patch_profile(db_path: Path, styles: list[dict], source_label: str, firefox: str | None = None) -> dict:
    theme_names = {style["name"] for style in styles}
    con = sqlite3.connect(db_path, timeout=10)
    con.execute("PRAGMA busy_timeout = 5000")
    # Firefox registers this on its own SQLite connection; declares no-op here
    # because our rows never reference external file_ids.
    con.create_function("update_refcount", 2, lambda old, new: None)
    try:
        store = con.execute(
            "SELECT id, auto_increment FROM object_store WHERE name = 'styles'"
        ).fetchone()
        if not store:
            raise RuntimeError(f"{source_label}: 找不到 Stylus 的 styles store")
        store_id, seq = int(store[0]), int(store[1] or 0)

        existing = con.execute(
            "SELECT key, data FROM object_data WHERE object_store_id = ?",
            (store_id,),
        ).fetchall()
        delete_keys: list[bytes] = []
        found_names: set[str] = set()
        for key, data in existing:
            names = row_theme_names(data, theme_names)
            if names:
                delete_keys.append(key)
                found_names.update(names)

        # Generate IDs above every existing ID so unrelated styles stay intact.
        base_id = max(seq, 1) + 1000
        writer_styles = []
        now_ms = int(time.time() * 1000)
        for index, style in enumerate(styles):
            item = dict(style)
            item["id"] = base_id + index
            item["installDate"] = now_ms + index
            writer_styles.append(item)

        new_rows = generate_idb_rows(writer_styles, find_firefox(firefox))

        before_count = len(existing)
        preserved = before_count - len(delete_keys)
        added = [name for name in theme_names if name not in found_names]
        updated = [name for name in theme_names if name in found_names]

        backup_dir = backup_db_files(db_path)
        con.execute("BEGIN IMMEDIATE")
        for key in delete_keys:
            con.execute(
                "DELETE FROM object_data WHERE object_store_id = ? AND key = ?",
                (store_id, key),
            )
        for key, data in new_rows:
            con.execute(
                "INSERT INTO object_data(object_store_id, key, index_data_values, file_ids, data) "
                "VALUES (?, ?, NULL, NULL, ?)",
                (store_id, key, data),
            )
        new_seq = max(seq, base_id + len(styles))
        con.execute(
            "UPDATE object_store SET auto_increment = ? WHERE id = ?",
            (new_seq, store_id),
        )
        con.commit()
        con.execute("PRAGMA wal_checkpoint(TRUNCATE)")

        # Read-back verification: all five theme names must exist exactly once.
        count = 0
        seen: dict[str, int] = {}
        for (data,) in con.execute(
            "SELECT data FROM object_data WHERE object_store_id = ?", (store_id,)
        ):
            for name in row_theme_names(data, theme_names):
                seen[name] = seen.get(name, 0) + 1
        missing = sorted(theme_names - set(seen))
        duplicated = sorted(name for name, n in seen.items() if n != 1)
        if missing or duplicated:
            raise RuntimeError(
                f"写后校验失败：missing={missing} duplicated={duplicated}"
            )
        return {
            "updated": updated,
            "added": added,
            "preserved": preserved,
            "backup": backup_dir,
            "db_path": db_path,
            "firefox_running": False,
        }
    except Exception:
        try:
            con.rollback()
        except sqlite3.Error:
            pass
        raise
    finally:
        con.close()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--profile", help="Firefox profile directory (default: auto-detect)")
    parser.add_argument("--firefox", help="Firefox executable (default: auto-detect)")
    parser.add_argument(
        "--wait",
        type=float,
        default=0,
        metavar="SECONDS",
        help="若 Firefox 仍在运行，最多等待 N 秒直到它退出",
    )
    parser.add_argument("--no-build", action="store_true", help="先不运行 build.py")
    parser.add_argument("--dry-run", action="store_true", help="只显示将要更新的样式，不写入数据库")
    args = parser.parse_args()

    if not args.no_build:
        subprocess.run([sys.executable, str(STYLUS_DIR / "build.py")], check=True)

    styles = json.loads(BACKUP_FILE.read_text(encoding="utf-8"))
    if not isinstance(styles, list) or not styles:
        raise SystemExit(f"备份 JSON 内容不对：{BACKUP_FILE}")

    profile, db_path = find_profile(args.profile)
    pid = wait_until_unlocked(profile, args.wait)
    if pid:
        print(
            f"Firefox 正在使用该 profile（PID {pid}）。请先完全退出 Firefox，再运行此脚本。",
            file=sys.stderr,
        )
        return 2

    if args.dry_run:
        print(f"profile: {profile}")
        print(f"Stylus DB: {db_path}")
        print("将更新/新增样式：")
        for style in styles:
            print(f"  - {style['name']}")
        return 0

    result = patch_profile(db_path, styles, source_label=str(db_path), firefox=args.firefox)
    print(f"profile: {profile}")
    print(f"Stylus DB: {db_path}")
    print(f"更新 {len(result['updated'])} 份，新增 {len(result['added'])} 份；保留其他样式 {result['preserved']} 份")
    for name in result["updated"]:
        print(f"  [更新] {name}")
    for name in result["added"]:
        print(f"  [新增] {name}")
    print(f"数据库备份：{result['backup']}")
    print("完成。重新打开 Firefox 后 Stylus 样式即生效（如已打开，刷新页面即可）。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
