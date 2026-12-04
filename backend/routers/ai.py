from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.schemas import AiSettingsIn, AiSettingsOut, AiTestIn, AiTestOut, GenerateSimilarIn, GenerateSimilarOut
from backend.services import ai_service, settings_service

router = APIRouter(prefix="/api/ai", tags=["ai"])


@router.get("/settings", response_model=AiSettingsOut)
def get_settings(db: Session = Depends(get_db)):
    return settings_service.get_ai_settings(db)


@router.put("/settings", response_model=AiSettingsOut)
def put_settings(data: AiSettingsIn, db: Session = Depends(get_db)):
    return settings_service.update_ai_settings(db, data)


@router.post("/test", response_model=AiTestOut)
def test(data: AiTestIn, db: Session = Depends(get_db)):
    return ai_service.test_connection(db, data.provider)


# Hàm đồng bộ => FastAPI chạy trong threadpool, không chặn các request khác khi chờ AI.
@router.post("/generate-similar", response_model=GenerateSimilarOut)
def generate_similar(data: GenerateSimilarIn, db: Session = Depends(get_db)):
    return ai_service.generate_similar(db, data)
