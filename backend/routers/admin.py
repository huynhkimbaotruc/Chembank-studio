"""GĐ5: Trung tâm Quản trị — thống kê, tối ưu, lưu trữ phân tách, xuất Excel/Word, sao lưu & khôi phục."""
from __future__ import annotations

from typing import Optional
from urllib.parse import quote

from fastapi import APIRouter, BackgroundTasks, Depends, File, Query, UploadFile
from fastapi.responses import FileResponse, Response
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.schemas import ArchiveIn, JobOut, OptimizeImagesIn, OrphanDeleteIn
from backend.services import archive_service, backup_service, export_service, jobs, maintenance_service, stats_service

router = APIRouter(prefix="/api/admin", tags=["admin"])

DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
XLSX_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _disposition(filename: str) -> str:
    return f"attachment; filename=\"{filename.encode('ascii', 'ignore').decode()}\"; filename*=UTF-8''{quote(filename)}"


def _download(data: bytes, filename: str, media_type: str, headers: Optional[dict] = None) -> Response:
    return Response(content=data, media_type=media_type,
                    headers={"Content-Disposition": _disposition(filename), **(headers or {})})


def _file(path, filename: str, media_type: str = "application/zip", background=None) -> FileResponse:
    return FileResponse(path, media_type=media_type, headers={"Content-Disposition": _disposition(filename)},
                        background=background)


# ---------------------------------------------------------------- thống kê + tác vụ nền
@router.get("/stats")
def stats(db: Session = Depends(get_db)):
    return stats_service.get_stats(db)


@router.get("/jobs/{job_id}", response_model=JobOut)
def job_status(job_id: str):
    return jobs.get(job_id)


# ---------------------------------------------------------------- ảnh
@router.post("/images/optimize", response_model=JobOut)
def optimize_images(data: OptimizeImagesIn):
    title = "Thử nén ảnh (không ghi)" if data.dry_run else "Nén ảnh hàng loạt"
    job = jobs.start("images", title, lambda j: maintenance_service.optimize_images_job(j, data.dry_run, data.max_width))
    return job.to_dict()


@router.get("/images/orphans")
def orphans(db: Session = Depends(get_db)):
    return maintenance_service.scan_orphans(db)


@router.post("/images/orphans/delete")
def delete_orphans(data: OrphanDeleteIn, db: Session = Depends(get_db)):
    return maintenance_service.move_to_trash(db, data.names)


@router.post("/trash/restore")
def restore_trash():
    return maintenance_service.restore_trash()


@router.post("/trash/empty")
def empty_trash():
    return maintenance_service.empty_trash()


# ---------------------------------------------------------------- CSDL
@router.post("/db/optimize", response_model=JobOut)
def optimize_db():
    job = jobs.start("db", "Chống phân mảnh & tối ưu CSDL", lambda j: maintenance_service.optimize_database())
    return job.to_dict()


# ---------------------------------------------------------------- xuất Excel / Word
@router.get("/export.xlsx")
def export_xlsx(node_ids: list[int] = Query(default=[]), db: Session = Depends(get_db)):
    data, name = export_service.export_xlsx(db, node_ids or None)
    return _download(data, name, XLSX_MIME)


@router.get("/export-book.docx")
def export_book(node_id: int, with_ids: bool = True, db: Session = Depends(get_db)):
    data, name, warnings = export_service.export_book(db, node_id, with_ids)
    return _download(data, name, DOCX_MIME, {"X-Export-Warnings": str(len(warnings))})


# ---------------------------------------------------------------- sao lưu / khôi phục
@router.get("/backup")
def backup(background: BackgroundTasks):
    path, name = backup_service.make_backup_file()
    background.add_task(backup_service.cleanup, path)
    return _file(path, name, background=background)


@router.post("/restore")
def restore(file: UploadFile = File(...)):
    path = backup_service.save_upload(file.file)
    try:
        return backup_service.restore_backup(path)
    finally:
        backup_service.cleanup(path)


@router.get("/backups")
def auto_backups():
    return backup_service.list_auto_backups()


@router.get("/backups/{name}")
def download_auto_backup(name: str):
    return _file(backup_service.auto_backup_path(name), name)


# ---------------------------------------------------------------- lưu trữ phân tách
@router.get("/archives")
def list_archives():
    return archive_service.list_archives()


@router.get("/archives/preview")
def archive_preview(node_id: Optional[int] = None, school_year: Optional[str] = None, db: Session = Depends(get_db)):
    return archive_service.preview(db, node_id, school_year)


@router.post("/archives")
def create_archive(data: ArchiveIn, db: Session = Depends(get_db)):
    return archive_service.create_archive(db, data.node_id, data.school_year, data.remove, data.keep_used)


@router.post("/archives/import")
def import_archive(file: UploadFile = File(...), db: Session = Depends(get_db)):
    path = backup_service.save_upload(file.file)
    try:
        return archive_service.import_archive(db, path)
    finally:
        backup_service.cleanup(path)


@router.get("/archives/{name}")
def download_archive(name: str):
    return _file(archive_service.archive_path(name), name)


@router.post("/archives/{name}/restore")
def restore_archive(name: str, db: Session = Depends(get_db)):
    return archive_service.import_archive(db, archive_service.archive_path(name))


@router.delete("/archives/{name}")
def delete_archive(name: str):
    archive_service.delete_archive(name)
    return {"ok": True}
