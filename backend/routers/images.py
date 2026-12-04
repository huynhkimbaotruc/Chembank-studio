from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile

from backend.config import ALLOWED_IMAGE_EXT
from backend.services import image_service

router = APIRouter(prefix="/api/images", tags=["images"])

MAX_BYTES = 15 * 1024 * 1024
_MIME_EXT = {"image/png": ".png", "image/jpeg": ".jpg", "image/gif": ".gif", "image/webp": ".webp",
             "image/svg+xml": ".svg", "image/bmp": ".bmp"}


@router.post("", status_code=201)
async def upload_image(file: UploadFile = File(...)):
    """Nhận ảnh (chọn file / dán clipboard / kéo thả), nén tối ưu, lưu dạng tạm.
    Ảnh được đổi tên theo Smart ID khi câu hỏi chứa nó được lưu."""
    ext = Path(file.filename or "").suffix.lower() or _MIME_EXT.get(file.content_type or "", "")
    if ext not in ALLOWED_IMAGE_EXT:
        raise HTTPException(400, f"Định dạng ảnh không hỗ trợ. Cho phép: {', '.join(sorted(ALLOWED_IMAGE_EXT))}")
    data = await file.read()
    if len(data) > MAX_BYTES:
        raise HTTPException(400, "Ảnh vượt quá 15 MB.")
    name, warning = image_service.save_temp_image(data, ext)
    return {"filename": name, "url": f"/images/{name}", "warning": warning}
