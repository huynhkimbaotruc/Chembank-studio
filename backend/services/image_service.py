"""Lưu, nén ảnh và gắn tên file theo Smart ID.

Vòng đời một ảnh:
1. Tải lên / dán từ clipboard / trích từ Word -> nén -> lưu `tmp_<uuid>.<ext>`.
2. Câu hỏi tham chiếu ảnh trong văn bản bằng cú pháp `![](tên_file)`.
3. Khi câu hỏi được lưu, mọi ảnh `tmp_*` được sao thành `<SMART-ID>_<n>.<ext>`,
   văn bản được cập nhật; ảnh tmp được xóa SAU khi commit thành công.
4. Ảnh tmp mồ côi (> 48h) được dọn khi khởi động.
"""
from __future__ import annotations

import io
import re
import shutil
import time
import uuid
from pathlib import Path

from backend.config import IMAGE_MAX_SIDE, IMAGES_DIR, TMP_IMAGE_PREFIX

IMG_REF_RE = re.compile(r"!\[[^\]]*\]\(([A-Za-z0-9_.\-]+)\)")
_SAFE_RE = re.compile(r"[^A-Za-z0-9\-]")


# ---------------------------------------------------------------- nén ảnh
def optimize_image(data: bytes, ext: str) -> tuple[bytes, str, str | None]:
    """Trả về (bytes, ext mới, cảnh báo|None). Giữ ảnh gốc nếu không xử lý được."""
    ext = ext.lower()
    if ext in (".svg", ".gif"):
        return data, ext, None
    try:
        from PIL import Image, ImageOps

        im = Image.open(io.BytesIO(data))
        im.load()
    except Exception:
        if ext in (".emf", ".wmf"):
            return data, ext, "Ảnh EMF/WMF (thường từ ChemDraw/Equation) không chuyển được sang PNG — trình duyệt có thể không hiển thị."
        return data, ext, None

    try:
        im = ImageOps.exif_transpose(im)
        resized = max(im.size) > IMAGE_MAX_SIDE
        if resized:
            im.thumbnail((IMAGE_MAX_SIDE, IMAGE_MAX_SIDE), Image.LANCZOS)
        has_alpha = im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info)
        out = io.BytesIO()
        if ext in (".jpg", ".jpeg") and not has_alpha:
            im.convert("RGB").save(out, "JPEG", quality=90, optimize=True, progressive=True)
            new_ext = ".jpg"
        else:
            # Sơ đồ, công thức cấu tạo, đồ thị: PNG nén không mất dữ liệu -> nét tuyệt đối
            if im.mode not in ("RGB", "RGBA", "L", "LA", "P"):
                im = im.convert("RGBA" if has_alpha else "RGB")
            im.save(out, "PNG", optimize=True)
            new_ext = ".png"
        result = out.getvalue()
        same_kind = new_ext == ext or (new_ext == ".jpg" and ext == ".jpeg")
        if same_kind and not resized and len(result) >= len(data):
            return data, ext, None
        return result, new_ext, None
    except Exception:
        return data, ext, None


def save_temp_image(data: bytes, ext: str) -> tuple[str, str | None]:
    data, ext, warning = optimize_image(data, ext)
    name = f"{TMP_IMAGE_PREFIX}{uuid.uuid4().hex[:16]}{ext}"
    (IMAGES_DIR / name).write_bytes(data)
    return name, warning


# ---------------------------------------------------------------- đổi tên theo Smart ID
def find_refs(text: str) -> list[str]:
    return IMG_REF_RE.findall(text or "")


def plan_rename(smart_id: str, refs: list[str]) -> dict[str, str]:
    """Map ảnh tmp -> tên chính thức `<SMARTID>_<n>.<ext>` (không trùng file sẵn có)."""
    base = _SAFE_RE.sub("", smart_id) or "Q"
    mapping: dict[str, str] = {}
    n = 1
    for ref in dict.fromkeys(refs):
        if not ref.startswith(TMP_IMAGE_PREFIX) or not (IMAGES_DIR / ref).exists():
            continue
        ext = Path(ref).suffix.lower()
        while True:
            dst = f"{base}_{n}{ext}"
            n += 1
            if not (IMAGES_DIR / dst).exists() and dst not in mapping.values():
                break
        mapping[ref] = dst
    return mapping


def replace_refs(text: str, mapping: dict[str, str]) -> str:
    if not text or not mapping:
        return text
    return IMG_REF_RE.sub(lambda m: m.group(0).replace(m.group(1), mapping.get(m.group(1), m.group(1))), text)


def copy_planned(mapping: dict[str, str]) -> None:
    for src, dst in mapping.items():
        shutil.copy2(IMAGES_DIR / src, IMAGES_DIR / dst)


def remove_files(names) -> None:
    for name in names:
        try:
            (IMAGES_DIR / name).unlink(missing_ok=True)
        except OSError:
            pass


def cleanup_temp_images(max_age_hours: float = 48) -> int:
    cutoff = time.time() - max_age_hours * 3600
    removed = 0
    for p in IMAGES_DIR.glob(f"{TMP_IMAGE_PREFIX}*"):
        try:
            if p.stat().st_mtime < cutoff:
                p.unlink()
                removed += 1
        except OSError:
            pass
    return removed
