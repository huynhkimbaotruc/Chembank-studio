"""GĐ5: sao lưu toàn hệ thống (.zip = chembank.db + images/) và khôi phục 1-click.

- Sao lưu dùng SQLite backup API => bản chụp nhất quán kể cả khi ứng dụng đang chạy.
- Khôi phục: kiểm tra gói → tự sao lưu trạng thái hiện tại vào data/backups/ → chép CSDL bằng backup API
  → thay thư mục ảnh → chạy lại migration (gói cũ được nâng cấp schema tự động).
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sqlite3
import tempfile
import time
import zipfile
from datetime import datetime
from pathlib import Path

from fastapi import HTTPException

from backend.config import APP_VERSION, AUTO_BACKUP_KEEP, BACKUPS_DIR, DB_PATH, IMAGES_DIR
from backend.database import engine
from backend.migrations import prepare_database

SAFE_NAME_RE = re.compile(r"^[A-Za-z0-9_.\-]+$")
_STORED = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".zip"}


def _temp_path(suffix: str) -> Path:
    fd, name = tempfile.mkstemp(prefix="chembank_", suffix=suffix)
    os.close(fd)
    return Path(name)


def snapshot_db(dst: Path) -> None:
    src = sqlite3.connect(DB_PATH)
    out = sqlite3.connect(dst)
    try:
        src.backup(out)
    finally:
        out.close()
        src.close()


def _db_summary(path: Path) -> dict:
    con = sqlite3.connect(path)
    try:
        q = con.execute("SELECT count(*) FROM questions").fetchone()[0]
        e = con.execute("SELECT count(*) FROM exams").fetchone()[0]
    finally:
        con.close()
    return {"questions": q, "exams": e}


def build_backup(dst: Path) -> dict:
    """Ghi gói sao lưu vào `dst`; trả về thông tin tóm tắt."""
    tmp_db = _temp_path(".db")
    try:
        snapshot_db(tmp_db)
        summary = _db_summary(tmp_db)
        images = sorted(p for p in IMAGES_DIR.iterdir() if p.is_file() and SAFE_NAME_RE.match(p.name))
        info = {
            "format": "chembank-backup",
            "app_version": APP_VERSION,
            "created_at": datetime.now().isoformat(timespec="seconds"),
            **summary,
            "images": len(images),
        }
        with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED, allowZip64=True) as zf:
            zf.writestr("backup_info.json", json.dumps(info, ensure_ascii=False, indent=2))
            zf.write(tmp_db, "chembank.db")
            for p in images:  # ảnh đã nén sẵn => lưu thẳng, nhanh hơn nhiều
                comp = zipfile.ZIP_STORED if p.suffix.lower() in _STORED else zipfile.ZIP_DEFLATED
                zf.write(p, f"images/{p.name}", compress_type=comp)
        return info
    finally:
        tmp_db.unlink(missing_ok=True)


def backup_filename() -> str:
    return f"ChemBank_Backup_{datetime.now():%Y-%m-%d}.zip"


def make_backup_file() -> tuple[Path, str]:
    path = _temp_path(".zip")
    build_backup(path)
    return path, backup_filename()


# ---------------------------------------------------------------- bản sao lưu tự động
def list_auto_backups() -> list[dict]:
    if not BACKUPS_DIR.is_dir():
        return []
    out = []
    for p in sorted(BACKUPS_DIR.glob("*.zip"), key=lambda p: p.stat().st_mtime, reverse=True):
        st = p.stat()
        out.append({"name": p.name, "size": st.st_size, "created_at": datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds")})
    return out


def auto_backup_path(name: str) -> Path:
    path = (BACKUPS_DIR / name).resolve()
    if path.parent != BACKUPS_DIR.resolve() or not path.is_file() or not SAFE_NAME_RE.match(name):
        raise HTTPException(404, "Không tìm thấy bản sao lưu.")
    return path


def _auto_backup() -> str:
    BACKUPS_DIR.mkdir(parents=True, exist_ok=True)
    name = f"Truoc_khoi_phuc_{datetime.now():%Y-%m-%d_%H%M%S}.zip"
    build_backup(BACKUPS_DIR / name)
    olds = sorted(BACKUPS_DIR.glob("Truoc_khoi_phuc_*.zip"), key=lambda p: p.stat().st_mtime, reverse=True)
    for p in olds[AUTO_BACKUP_KEEP:]:
        p.unlink(missing_ok=True)
    return name


# ---------------------------------------------------------------- khôi phục
def inspect_backup(zip_path: Path) -> dict:
    try:
        zf = zipfile.ZipFile(zip_path)
    except zipfile.BadZipFile:
        raise HTTPException(422, "File không phải gói .zip hợp lệ.")
    with zf:
        names = zf.namelist()
        if "chembank.db" not in names:
            raise HTTPException(422, "Gói không có chembank.db — đây không phải bản sao lưu ChemBank Studio.")
        images = [n[len("images/"):] for n in names if n.startswith("images/") and SAFE_NAME_RE.match(n[len("images/"):] or "")]
        info = {}
        if "backup_info.json" in names:
            try:
                info = json.loads(zf.read("backup_info.json"))
            except Exception:
                info = {}
    return {"images": images, "info": info}


def restore_backup(zip_path: Path) -> dict:
    meta = inspect_backup(zip_path)
    work = Path(tempfile.mkdtemp(prefix="chembank_restore_"))
    try:
        with zipfile.ZipFile(zip_path) as zf:
            zf.extract("chembank.db", work)
            new_db = work / "chembank.db"
            # Kiểm tra CSDL trong gói
            try:
                con = sqlite3.connect(new_db)
                ok = con.execute("PRAGMA quick_check").fetchone()[0]
                tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                con.close()
            except sqlite3.DatabaseError as e:
                raise HTTPException(422, f"CSDL trong gói bị hỏng: {e}")
            if ok != "ok":
                raise HTTPException(422, f"CSDL trong gói bị lỗi toàn vẹn: {ok}")
            if not {"questions", "taxonomy_nodes"} <= tables:
                raise HTTPException(422, "CSDL trong gói thiếu bảng câu hỏi/cây phân loại.")
            img_dir = work / "images"
            img_dir.mkdir()
            for name in meta["images"]:
                with zf.open(f"images/{name}") as src, open(img_dir / name, "wb") as dst:
                    shutil.copyfileobj(src, dst)

        safety = _auto_backup()

        # 1) CSDL: đóng mọi kết nối rồi chép trang bằng backup API (giữ nguyên file, không sinh WAL)
        engine.dispose()
        src = sqlite3.connect(new_db)
        dst = sqlite3.connect(DB_PATH)
        try:
            src.backup(dst)
            dst.execute("PRAGMA journal_mode=DELETE")
        finally:
            dst.close()
            src.close()
        engine.dispose()

        # 2) Ảnh: thay toàn bộ (bản cũ đã nằm trong gói sao lưu tự động)
        for p in IMAGES_DIR.iterdir():
            if p.is_file():
                p.unlink()
        for p in img_dir.iterdir():
            shutil.move(str(p), str(IMAGES_DIR / p.name))

        applied = prepare_database(engine)
        summary = _db_summary(DB_PATH)
        return {
            **summary,
            "images": len(meta["images"]),
            "backup_info": meta["info"],
            "safety_backup": safety,
            "upgraded": applied,
        }
    finally:
        shutil.rmtree(work, ignore_errors=True)


def save_upload(fileobj, suffix: str = ".zip") -> Path:
    path = _temp_path(suffix)
    with open(path, "wb") as out:
        shutil.copyfileobj(fileobj, out, length=1024 * 1024)
    return path


def cleanup(path: Path) -> None:
    for _ in range(3):
        try:
            path.unlink(missing_ok=True)
            return
        except PermissionError:  # Windows: file còn đang được đóng
            time.sleep(0.3)
