"""GĐ5: bảo trì dữ liệu — tham chiếu ảnh, ảnh rác + thùng rác, nén ảnh hàng loạt, tối ưu CSDL."""
from __future__ import annotations

import io
import os
import re
import shutil
import time
from collections import defaultdict
from pathlib import Path

from fastapi import HTTPException
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from backend import migrations
from backend.config import (
    DB_PATH,
    IMAGES_DIR,
    OPTIMIZE_MAX_WIDTH,
    TMP_IMAGE_PREFIX,
    TMP_ORPHAN_MIN_AGE_HOURS,
    TRASH_DIR,
)
from backend.database import SessionLocal, engine
from backend.models import Question
from backend.services import image_service as img_svc
from backend.services.jobs import Job

SAFE_NAME_RE = re.compile(r"^[A-Za-z0-9_.\-]+$")
SKIP_EXT = {".svg", ".gif", ".emf", ".wmf"}


# ---------------------------------------------------------------- tiện ích dung lượng
def dir_size(path: Path) -> tuple[int, int]:
    """(tổng byte, số file) — không đệ quy vào thư mục con."""
    total = count = 0
    if path.is_dir():
        with os.scandir(path) as it:
            for e in it:
                if e.is_file():
                    total += e.stat().st_size
                    count += 1
    return total, count


def tree_size(path: Path) -> tuple[int, int]:
    total = count = 0
    if path.is_dir():
        for root, _dirs, files in os.walk(path):
            for f in files:
                try:
                    total += os.path.getsize(os.path.join(root, f))
                    count += 1
                except OSError:
                    pass
    return total, count


# ---------------------------------------------------------------- tham chiếu ảnh
def question_image_refs(q: Question) -> set[str]:
    refs = set(img_svc.find_refs(q.content)) | set(img_svc.find_refs(q.solution)) | set(img_svc.find_refs(q.answer))
    for o in q.options or []:
        if isinstance(o, dict):
            refs |= set(img_svc.find_refs(str(o.get("content", ""))))
    refs |= {x for x in (q.images or []) if isinstance(x, str)}
    return refs


def image_usage(db: Session) -> dict[str, set[int]]:
    """tên ảnh -> tập id câu hỏi tham chiếu."""
    usage: dict[str, set[int]] = defaultdict(set)
    for q in db.scalars(select(Question)).yield_per(500):
        for name in question_image_refs(q):
            usage[name].add(q.id)
    return usage


def scan_orphans(db: Session) -> dict:
    usage = image_usage(db)
    cutoff = time.time() - TMP_ORPHAN_MIN_AGE_HOURS * 3600
    orphans, total = [], 0
    with os.scandir(IMAGES_DIR) as it:
        for e in it:
            if not e.is_file() or e.name in usage:
                continue
            st = e.stat()
            is_tmp = e.name.startswith(TMP_IMAGE_PREFIX)
            if is_tmp and st.st_mtime > cutoff:
                continue  # có thể đang được soạn trong trình soạn thảo
            orphans.append({"name": e.name, "size": st.st_size, "mtime": st.st_mtime, "temp": is_tmp})
            total += st.st_size
    orphans.sort(key=lambda o: o["name"])
    # Ảnh được tham chiếu nhưng không có file
    missing: list[dict] = []
    names_missing = [n for n in usage if not (IMAGES_DIR / n).exists()]
    if names_missing:
        ids = {i for n in names_missing for i in usage[n]}
        sid = dict(db.execute(select(Question.id, Question.smart_id).where(Question.id.in_(ids))).all())
        missing = [{"name": n, "smart_ids": sorted(sid.get(i, "?") for i in usage[n])} for n in sorted(names_missing)]
    return {"orphans": orphans, "total_size": total, "missing": missing, "referenced": len(usage)}


def move_to_trash(db: Session, names: list[str]) -> dict:
    """Chuyển ảnh rác vào data/trash/images (kiểm tra lại: vẫn không được tham chiếu)."""
    usage = image_usage(db)
    TRASH_DIR.mkdir(parents=True, exist_ok=True)
    moved, skipped, size = 0, [], 0
    for name in dict.fromkeys(names):
        src = IMAGES_DIR / name
        if not SAFE_NAME_RE.match(name) or name in usage or not src.is_file():
            skipped.append(name)
            continue
        dst = TRASH_DIR / name
        if dst.exists():
            dst = TRASH_DIR / f"{src.stem}__{int(time.time())}{src.suffix}"
        size += src.stat().st_size
        shutil.move(str(src), str(dst))
        moved += 1
    return {"moved": moved, "skipped": skipped, "size": size}


def restore_trash() -> dict:
    restored, kept = 0, 0
    if TRASH_DIR.is_dir():
        for p in TRASH_DIR.iterdir():
            if not p.is_file():
                continue
            name = re.sub(r"__\d+(\.[^.]+)$", r"\1", p.name)
            dst = IMAGES_DIR / name
            if dst.exists():
                kept += 1
                continue
            shutil.move(str(p), str(dst))
            restored += 1
    return {"restored": restored, "kept_in_trash": kept}


def empty_trash() -> dict:
    size, count = dir_size(TRASH_DIR)
    if TRASH_DIR.is_dir():
        shutil.rmtree(TRASH_DIR, ignore_errors=True)
    return {"deleted": count, "size": size}


# ---------------------------------------------------------------- nén ảnh hàng loạt
def _encode_png(im) -> bytes:
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    return buf.getvalue()


def _encode_jpeg(im, quality: int = 85) -> bytes:
    buf = io.BytesIO()
    im.convert("RGB").save(buf, "JPEG", quality=quality, optimize=True, progressive=True, subsampling="4:2:0")
    return buf.getvalue()


def compress_image(data: bytes, ext: str, max_width: int = OPTIMIZE_MAX_WIDTH) -> tuple[bytes, str, str] | None:
    """Trả về (bytes mới, ext mới, mô tả) nếu nén có lợi, ngược lại None.

    - Rộng > max_width => thu nhỏ (LANCZOS).
    - Sơ đồ/công thức (≤ 256 màu): PNG bảng màu, giữ nguyên từng điểm ảnh.
    - Ảnh chụp màn hình/đồ họa có khử răng cưa (≤ 8192 màu): PNG 256 màu không dither — sắc nét khi in.
    - Ảnh chụp thật (nhiều màu, không trong suốt): JPEG chất lượng 85.
    """
    from PIL import Image, ImageOps

    try:
        im = Image.open(io.BytesIO(data))  # chỉ đọc phần đầu file
        # Đường tắt: ảnh không cần thu nhỏ và đã gọn (PNG bảng màu / JPEG nén sẵn) => bỏ qua, không giải mã
        if im.width <= max_width:
            if ext == ".png" and im.mode == "P":
                return None
            if ext in (".jpg", ".jpeg") and len(data) < im.width * im.height * 0.25:
                return None
        im.load()
    except Exception:
        return None
    if getattr(im, "is_animated", False):
        return None
    im = ImageOps.exif_transpose(im)
    notes = []
    if im.width > max_width:
        h = max(1, round(im.height * max_width / im.width))
        im = im.convert("RGBA" if "A" in im.getbands() or "transparency" in im.info else "RGB").resize((max_width, h), Image.LANCZOS)
        notes.append(f"thu nhỏ còn {max_width}px")

    has_alpha = "A" in im.getbands() or "transparency" in im.info
    rgba = im.convert("RGBA") if has_alpha else im.convert("RGB")
    if has_alpha and rgba.getchannel("A").getextrema() == (255, 255):
        rgba, has_alpha = rgba.convert("RGB"), False

    candidates: list[tuple[bytes, str, str]] = []
    colors = rgba.getcolors(8192)
    if ext in (".jpg", ".jpeg") and colors is None:
        candidates.append((_encode_jpeg(rgba), ".jpg", "JPEG q85"))
    elif colors is not None and len(colors) <= 256:
        if has_alpha:
            pal = rgba.quantize(colors=256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
        else:  # bảng màu đúng bằng các màu sẵn có => không mất điểm ảnh nào
            flat = [v for _n, c in colors for v in c[:3]]
            pal_img = Image.new("P", (1, 1))
            pal_img.putpalette(flat + [0] * (768 - len(flat)))
            pal = rgba.quantize(palette=pal_img, dither=Image.Dither.NONE)
        candidates.append((_encode_png(pal), ".png", "PNG bảng màu"))
    elif colors is not None:
        pal = rgba.quantize(colors=256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
        candidates.append((_encode_png(pal), ".png", "PNG 256 màu"))
    else:  # ảnh chụp
        if not has_alpha:
            candidates.append((_encode_jpeg(rgba), ".jpg", "JPEG q85"))
        candidates.append((_encode_png(rgba.quantize(colors=256, method=Image.Quantize.FASTOCTREE)), ".png", "PNG 256 màu"))
        if has_alpha:  # ảnh chụp trong suốt: thêm phương án PNG không mất dữ liệu
            candidates.append((_encode_png(rgba), ".png", "PNG tối ưu"))

    best = min(candidates, key=lambda c: len(c[0]))
    resized = bool(notes)
    if not resized and len(best[0]) > len(data) * 0.9:
        return None  # lợi chưa tới 10% => giữ bản gốc
    if len(best[0]) >= len(data):
        return None
    return best[0], best[1], ", ".join(notes + [best[2]])


def _unique_name(stem: str, ext: str, taken: set[str]) -> str:
    name = f"{stem}{ext}"
    n = 2
    while name in taken or (IMAGES_DIR / name).exists():
        name = f"{stem}-{n}{ext}"
        n += 1
    return name


def optimize_images_job(job: Job, dry_run: bool, max_width: int) -> dict:
    with SessionLocal() as db:
        usage = image_usage(db)
    files = sorted(
        p for p in IMAGES_DIR.iterdir()
        if p.is_file() and p.name in usage and p.suffix.lower() not in SKIP_EXT and not p.name.startswith(TMP_IMAGE_PREFIX)
    )
    job.progress(0, len(files), "Đang quét ảnh…")
    before = after = 0
    changed, renamed, errors = 0, 0, []
    samples: list[dict] = []
    for i, path in enumerate(files, 1):
        try:
            data = path.read_bytes()
            res = compress_image(data, path.suffix.lower(), max_width)
            before += len(data)
            if res is None:
                after += len(data)
            else:
                new_data, new_ext, note = res
                after += len(new_data)
                changed += 1
                if len(samples) < 200:
                    samples.append({"name": path.name, "before": len(data), "after": len(new_data), "note": note})
                if not dry_run:
                    if new_ext == path.suffix.lower() or (new_ext == ".jpg" and path.suffix.lower() == ".jpeg"):
                        tmp = path.with_name(path.name + ".opt")
                        tmp.write_bytes(new_data)
                        os.replace(tmp, path)
                    else:
                        new_name = _unique_name(path.stem, new_ext, set())
                        (IMAGES_DIR / new_name).write_bytes(new_data)
                        _rename_refs(usage[path.name], path.name, new_name)
                        path.unlink(missing_ok=True)
                        renamed += 1
        except Exception as e:  # noqa: BLE001 - ảnh hỏng không làm dừng cả đợt
            errors.append(f"{path.name}: {e}")
        if i % 5 == 0 or i == len(files):
            job.progress(i, message=f"{i}/{len(files)} ảnh")
    return {
        "dry_run": dry_run,
        "scanned": len(files),
        "changed": changed,
        "renamed": renamed,
        "before": before,
        "after": after,
        "saved": before - after,
        "errors": errors[:50],
        "samples": samples,
    }


def _rename_refs(question_ids: set[int], old: str, new: str) -> None:
    mapping = {old: new}
    with SessionLocal() as db:
        for q in db.scalars(select(Question).where(Question.id.in_(question_ids))):
            q.content = img_svc.replace_refs(q.content, mapping)
            q.solution = img_svc.replace_refs(q.solution, mapping)
            q.answer = img_svc.replace_refs(q.answer, mapping)
            q.options = [
                {**o, "content": img_svc.replace_refs(str(o.get("content", "")), mapping)} if isinstance(o, dict) else o
                for o in q.options or []
            ]
            q.images = [mapping.get(x, x) for x in q.images or []]
        db.commit()


# ---------------------------------------------------------------- tối ưu CSDL
def optimize_database() -> dict:
    t0 = time.time()
    size_before = DB_PATH.stat().st_size
    created = migrations.ensure_indexes(engine)
    refreshed = migrations.backfill_search_text(engine, only_empty=False)
    migrations.ensure_search_index(engine)
    fts = migrations.FTS_READY
    ft = migrations.FTS_TABLE
    # Kết nối trong pool có thể giữ cache cấu trúc FTS5 cũ sau khi 'rebuild' => làm mọi bước trên
    # MỘT kết nối mới, rồi bỏ pool để các yêu cầu sau mở kết nối mới.
    engine.dispose()
    with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
        if fts:
            conn.exec_driver_sql(f"INSERT INTO {ft}({ft}) VALUES ('rebuild')")
            conn.exec_driver_sql(f"INSERT INTO {ft}({ft}) VALUES ('optimize')")
        check = conn.exec_driver_sql("PRAGMA quick_check").scalar()
        conn.exec_driver_sql("REINDEX")
        conn.exec_driver_sql("ANALYZE")
        conn.exec_driver_sql("VACUUM")
        conn.exec_driver_sql("PRAGMA optimize")
    engine.dispose()
    if check != "ok":
        raise HTTPException(500, f"CSDL có lỗi toàn vẹn: {check}. Hãy khôi phục từ bản sao lưu.")
    size_after = DB_PATH.stat().st_size
    return {
        "integrity": check,
        "indexes_created": created,
        "search_text_refreshed": refreshed,
        "fts": fts,
        "size_before": size_before,
        "size_after": size_after,
        "seconds": round(time.time() - t0, 2),
    }


def db_index_info() -> dict:
    with engine.connect() as conn:
        names = [r[0] for r in conn.execute(text("SELECT name FROM sqlite_master WHERE type='index' AND name NOT LIKE 'sqlite_%'"))]
        page_count = conn.exec_driver_sql("PRAGMA page_count").scalar() or 0
        free = conn.exec_driver_sql("PRAGMA freelist_count").scalar() or 0
    return {
        "indexes": len(names),
        "missing_indexes": [n for n, _t, _c in migrations.INDEXES if n not in names],
        "fts": migrations.FTS_READY,
        "free_ratio": round(free / page_count, 3) if page_count else 0,
    }
