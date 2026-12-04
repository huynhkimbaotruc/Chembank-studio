"""Cài đặt hệ thống: thư mục dữ liệu (app_config.json), chọn thư mục bằng hộp thoại của hệ điều hành,
khởi động lại tiến trình (bản Desktop).

Đổi thư mục dữ liệu KHÔNG áp dụng ngay: các đường dẫn được tính 1 lần khi khởi động (config.py),
nên sau khi lưu cấu hình phải khởi động lại (tự động nếu chạy qua launcher Desktop).
"""
from __future__ import annotations

import base64
import os
import shutil
import sqlite3
import subprocess
import sys
import threading
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import HTTPException

from backend import app_paths, runtime
from backend.config import APP_VERSION, DATA_DIR, DATA_DIR_SOURCE, DATA_DIR_WARNING, DB_PATH
from backend.database import engine

DATA_SUBDIRS = ("images", "samples", "exports", "archives", "backups", "trash")
PICK_TIMEOUT = 600


def _db_count(db: Path) -> Optional[int]:
    try:
        con = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True, timeout=2)
        try:
            return con.execute("SELECT count(*) FROM questions").fetchone()[0]
        finally:
            con.close()
    except sqlite3.Error:
        return None


def _same_dir(a: Optional[str], b: Path) -> bool:
    try:
        return bool(a) and os.path.samefile(a, b)
    except OSError:
        return False


def info() -> dict:
    configured = app_paths.load_config().get("data_dir")
    return {
        "version": APP_VERSION,
        "mode": "desktop" if app_paths.is_desktop() else "source",
        "frozen": app_paths.is_frozen(),
        "platform": sys.platform,
        "data_dir": str(DATA_DIR),
        "data_dir_source": DATA_DIR_SOURCE,
        "data_dir_warning": DATA_DIR_WARNING,
        "default_data_dir": str(app_paths.default_data_dir()),
        "configured_data_dir": configured,
        # đã chọn thư mục khác nhưng tiến trình chưa khởi động lại (thư mục chọn vẫn tồn tại)
        "restart_pending": bool(configured) and DATA_DIR_SOURCE != "env" and Path(configured).is_dir()
        and not _same_dir(configured, DATA_DIR),
        "config_path": str(app_paths.config_path()),
        "needs_setup": app_paths.needs_setup(),
        "env_override": DATA_DIR_SOURCE == "env",
        "can_restart": runtime.restart_hook is not None,
        "port": runtime.port(),
        "db_size": DB_PATH.stat().st_size if DB_PATH.exists() else 0,
    }


def _normalize(raw: str) -> Path:
    s = (raw or "").strip().strip('"').strip("'")
    if not s:
        raise HTTPException(422, "Chưa nhập đường dẫn thư mục.")
    p = Path(os.path.expandvars(s)).expanduser()
    if not p.is_absolute():
        raise HTTPException(422, "Cần đường dẫn đầy đủ, ví dụ C:\\Users\\Ten\\OneDrive\\ChemBank_Data hoặc /Users/ten/OneDrive/ChemBank_Data.")
    return Path(os.path.abspath(p))


def _inside(child: Path, parent: Path) -> bool:
    try:
        child.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def inspect_folder(raw: str) -> dict:
    p = _normalize(raw)
    problem = None
    if app_paths.is_frozen() and (_inside(p, app_paths.install_dir()) or _inside(p, app_paths.resource_dir())):
        problem = "Không đặt dữ liệu bên trong thư mục cài đặt ứng dụng (sẽ bị xóa khi cập nhật/gỡ cài đặt)."
    elif p.exists() and not p.is_dir():
        problem = "Đường dẫn này là một file, không phải thư mục."
    elif not p.exists() and not p.parent.is_dir():
        problem = f"Thư mục cha không tồn tại: {p.parent}"
    elif p.resolve() != DATA_DIR.resolve() and (_inside(p, DATA_DIR) or _inside(DATA_DIR, p)):
        problem = "Thư mục mới không được nằm trong (hoặc chứa) thư mục dữ liệu hiện tại."
    db = p / "chembank.db"
    has_data = db.is_file()
    return {
        "path": str(p),
        "exists": p.is_dir(),
        "has_data": has_data,
        "questions": _db_count(db) if has_data else None,
        "db_size": db.stat().st_size if has_data else 0,
        "is_current": p.exists() and p.resolve() == DATA_DIR.resolve(),
        "problem": problem,
    }


def _check_writable(p: Path) -> None:
    probe = p / f".chembank_write_test_{os.getpid()}"
    try:
        probe.write_text("ok", encoding="utf-8")
        probe.unlink()
    except OSError as e:
        raise HTTPException(422, f"Không ghi được vào thư mục {p}: {e}")


def _copy_current_data(dst: Path) -> dict:
    """Chép dữ liệu hiện tại sang `dst` (CSDL bằng backup API => bản chụp nhất quán khi đang chạy)."""
    src = sqlite3.connect(DB_PATH)
    out = sqlite3.connect(dst / "chembank.db")
    try:
        src.backup(out)
        out.execute("PRAGMA journal_mode=DELETE")
    finally:
        out.close()
        src.close()
    files = 0
    for name in DATA_SUBDIRS:
        s = DATA_DIR / name
        if s.is_dir():
            shutil.copytree(s, dst / name, dirs_exist_ok=True)
            files += sum(1 for f in (dst / name).rglob("*") if f.is_file())
    return {"files": files}


def set_data_dir(raw: str, mode: str) -> dict:
    """mode: 'use' = dùng thư mục như hiện có (có thể đã có dữ liệu, VD OneDrive từ máy khác)
             'copy' = chép dữ liệu đang dùng sang thư mục mới (thư mục mới chưa có chembank.db)
             'fresh' = bắt đầu ngân hàng mới (trống + dữ liệu mẫu) ở thư mục mới."""
    if mode not in ("use", "copy", "fresh"):
        raise HTTPException(422, "Chế độ không hợp lệ.")
    st = inspect_folder(raw)
    if st["problem"]:
        raise HTTPException(422, st["problem"])
    p = Path(st["path"])
    if mode == "copy" and st["is_current"]:
        mode = "use"
    if mode in ("copy", "fresh") and st["has_data"]:
        raise HTTPException(409, "Thư mục này đã có chembank.db. Chọn “Dùng dữ liệu có sẵn” hoặc chọn thư mục khác (không ghi đè).")
    p.mkdir(exist_ok=True)
    _check_writable(p)
    copied = None
    if mode == "copy":
        copied = _copy_current_data(p)
    for name in ("images", "samples", "exports"):
        (p / name).mkdir(exist_ok=True)
    app_paths.save_config({"data_dir": str(p), "data_dir_set_at": datetime.now().isoformat(timespec="seconds")})
    return {
        "data_dir": str(p),
        "mode": mode,
        "copied": copied,
        "restart_required": not st["is_current"],
        "can_restart": runtime.restart_hook is not None,
        "env_override": DATA_DIR_SOURCE == "env",
    }


# ---------------------------------------------------------------- hộp thoại chọn thư mục
def _ps_quote(s: str) -> str:
    return "'" + s.replace("'", "''") + "'"


def pick_folder(initial: Optional[str]) -> Optional[str]:
    """Mở hộp thoại chọn thư mục của hệ điều hành trên chính máy này (máy chủ chạy cục bộ)."""
    start = initial if initial and Path(initial).is_dir() else str(app_paths.documents_dir())
    title = "Chọn thư mục lưu trữ dữ liệu ChemBank Studio"
    try:
        if sys.platform == "win32":
            script = (
                "Add-Type -AssemblyName System.Windows.Forms;"
                "[Console]::OutputEncoding=[Text.Encoding]::UTF8;"
                "$o=New-Object System.Windows.Forms.Form -Property @{TopMost=$true;ShowInTaskbar=$false;Opacity=0};"
                "$o.Show();$o.Activate();"
                "$d=New-Object System.Windows.Forms.FolderBrowserDialog;"
                f"$d.Description={_ps_quote(title)};$d.ShowNewFolderButton=$true;$d.SelectedPath={_ps_quote(start)};"
                "if($d.ShowDialog($o) -eq 'OK'){[Console]::Out.Write($d.SelectedPath)};$o.Close()"
            )
            enc = base64.b64encode(script.encode("utf-16-le")).decode()
            r = subprocess.run(
                ["powershell.exe", "-NoProfile", "-STA", "-ExecutionPolicy", "Bypass", "-EncodedCommand", enc],
                capture_output=True, timeout=PICK_TIMEOUT, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            out = r.stdout.decode("utf-8", "replace").strip()
            return out or None
        if sys.platform == "darwin":
            esc = lambda s: s.replace("\\", "\\\\").replace('"', '\\"')  # noqa: E731
            r = subprocess.run(
                ["osascript", "-e",
                 f'POSIX path of (choose folder with prompt "{esc(title)}" default location (POSIX file "{esc(start)}"))'],
                capture_output=True, text=True, timeout=PICK_TIMEOUT,
            )
            out = r.stdout.strip().rstrip("/")
            return out or None  # Hủy => osascript trả lỗi -128, stdout rỗng
        if shutil.which("zenity"):
            r = subprocess.run(["zenity", "--file-selection", "--directory", f"--title={title}", f"--filename={start}/"],
                               capture_output=True, text=True, timeout=PICK_TIMEOUT)
            return r.stdout.strip() or None
    except subprocess.TimeoutExpired:
        return None
    except OSError as e:
        raise HTTPException(501, f"Không mở được hộp thoại chọn thư mục ({e}). Hãy nhập đường dẫn thủ công.")
    raise HTTPException(501, "Máy này không hỗ trợ hộp thoại chọn thư mục. Hãy nhập đường dẫn thủ công.")


# ---------------------------------------------------------------- khởi động lại
def request_restart() -> dict:
    hook = runtime.restart_hook
    if hook is None:
        raise HTTPException(409, "Ứng dụng đang chạy bằng script (start_windows.bat / start_mac.command): hãy đóng cửa sổ đó rồi mở lại.")

    def later() -> None:
        engine.dispose()
        hook()

    threading.Timer(0.5, later).start()  # để kịp trả lời request này
    return {"ok": True}


def request_shutdown() -> dict:
    hook = runtime.shutdown_hook
    if hook is None:
        raise HTTPException(409, "Chỉ bản Desktop mới tắt được từ giao diện.")
    threading.Timer(0.5, hook).start()
    return {"ok": True}
