from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from backend.config import SAMPLES_DIR
from backend.database import get_db
from backend.schemas.imports import CommitIn, CommitOut, ParseOut
from backend.services import import_service

router = APIRouter(prefix="/api/import", tags=["import"])


@router.post("/parse", response_model=ParseOut)
async def parse(file: UploadFile = File(...), db: Session = Depends(get_db)):
    data = await file.read()
    return import_service.parse_file(db, file.filename or "", data)


@router.post("/commit", response_model=CommitOut)
def commit(data: CommitIn, db: Session = Depends(get_db)):
    return import_service.commit(db, data)


@router.get("/samples")
def list_samples():
    return [p.name for p in sorted(SAMPLES_DIR.glob("sample_import.*"))]


@router.get("/samples/{name}")
def get_sample(name: str):
    path = (SAMPLES_DIR / name).resolve()
    if path.parent != SAMPLES_DIR.resolve() or not path.is_file():
        raise HTTPException(404, "Không có file mẫu này.")
    return FileResponse(path, filename=name)
