"""Cài đặt hệ thống: thư mục dữ liệu + khởi động lại (bản Desktop)."""
from __future__ import annotations

from fastapi import APIRouter
from fastapi.concurrency import run_in_threadpool

from backend.schemas import DataDirIn, DataDirOut, FolderIn, FolderInfo, PickFolderIn, PickFolderOut, SystemInfo
from backend.services import system_service as svc

router = APIRouter(prefix="/api/system", tags=["system"])


@router.get("/info", response_model=SystemInfo)
def info():
    return svc.info()


@router.post("/inspect-folder", response_model=FolderInfo)
def inspect_folder(data: FolderIn):
    return svc.inspect_folder(data.path)


@router.put("/data-dir", response_model=DataDirOut)
def set_data_dir(data: DataDirIn):
    return svc.set_data_dir(data.path, data.mode)


@router.post("/pick-folder", response_model=PickFolderOut)
async def pick_folder(data: PickFolderIn):
    # hộp thoại có thể mở vài phút => chạy ngoài vòng lặp sự kiện
    return {"path": await run_in_threadpool(svc.pick_folder, data.initial)}


@router.post("/restart")
def restart():
    return svc.request_restart()


@router.post("/shutdown")
def shutdown():
    return svc.request_shutdown()
