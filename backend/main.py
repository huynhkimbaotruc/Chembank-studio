"""Điểm khởi chạy FastAPI.

Chạy từ thư mục gốc dự án:
    python -m uvicorn backend.main:app --port 8765
"""
from __future__ import annotations

import logging
import os
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend import app_paths, models  # noqa: F401  (models: đăng ký bảng)
from backend.config import APP_VERSION, DATA_DIR, DATA_DIR_WARNING, DB_PATH, FRONTEND_DIST, IMAGES_DIR
from backend.database import SessionLocal, engine
from backend.migrations import prepare_database
from backend.routers import admin, ai, exams, images, imports, questions, system, taxonomy
from backend.seed.samples import ensure_samples
from backend.seed.seed_data import seed_if_empty
from backend.services import image_service

log = logging.getLogger("chembank")
_STARTED_AT = time.time()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    applied = prepare_database(engine)
    if applied:
        log.info("Đã nâng cấp CSDL: %s", ", ".join(applied))
    with SessionLocal() as db:
        seed_if_empty(db)
    try:
        ensure_samples()
    except Exception as e:  # không để lỗi sinh file mẫu chặn khởi động
        log.warning("Không tạo được file mẫu import: %s", e)
    image_service.cleanup_temp_images()
    if DATA_DIR_WARNING:
        log.warning(DATA_DIR_WARNING)
    log.info("Thư mục dữ liệu: %s", DATA_DIR)
    yield


app = FastAPI(title="ChemBank Studio API", version=APP_VERSION, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(taxonomy.router)
app.include_router(questions.router)
app.include_router(exams.router)
app.include_router(images.router)
app.include_router(imports.router)
app.include_router(ai.router)
app.include_router(admin.router)
app.include_router(system.router)


@app.get("/api/health")
def health():
    """Uvicorn chỉ nhận request SAU KHI lifespan (migration + seed) xong => trả lời được là đã sẵn sàng.
    Launcher Desktop hỏi endpoint này để biết lúc nào mở cửa sổ giao diện."""
    return {
        "status": "ok",
        "ready": True,
        "app": "chembank-studio",
        "version": APP_VERSION,
        "db": str(DB_PATH),
        "data_dir": str(DATA_DIR),
        "mode": "desktop" if app_paths.is_desktop() else "source",
        "frontend": (FRONTEND_DIST / "index.html").exists(),
        "pid": os.getpid(),
        "uptime": round(time.time() - _STARTED_AT, 1),
    }


app.mount("/images", StaticFiles(directory=IMAGES_DIR), name="images")

# Bản build frontend (npm run build) được phục vụ trực tiếp => chỉ cần 1 tiến trình.
if (FRONTEND_DIST / "index.html").exists():
    app.mount("/", StaticFiles(directory=FRONTEND_DIST, html=True), name="frontend")
