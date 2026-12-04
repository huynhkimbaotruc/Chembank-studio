from __future__ import annotations

from typing import Optional
from urllib.parse import quote

from fastapi import APIRouter, Depends
from fastapi.responses import PlainTextResponse, Response
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.schemas import (
    AvailabilityOut,
    ExamCreate,
    ExamDetail,
    ExamSettings,
    ExamSummary,
    MatrixIn,
    MatrixOut,
    QuestionOut,
    ShuffleIn,
    SwapIn,
)
from backend.services import exam_builder_service as builder
from backend.services import exam_service as svc

router = APIRouter(prefix="/api/exams", tags=["exams"])

DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


def _download(data: bytes, filename: str, media_type: str) -> Response:
    # RFC 5987: tên file có dấu tiếng Việt
    disp = f"attachment; filename=\"{filename.encode('ascii', 'ignore').decode()}\"; filename*=UTF-8''{quote(filename)}"
    return Response(content=data, media_type=media_type, headers={"Content-Disposition": disp})


# ---------------------------------------------------------------- tạo đề (ma trận / đổi câu)
@router.post("/matrix/availability", response_model=AvailabilityOut)
def matrix_availability(data: MatrixIn, db: Session = Depends(get_db)):
    return {"available": builder.availability(db, data)}


@router.post("/matrix/generate", response_model=MatrixOut)
def matrix_generate(data: MatrixIn, db: Session = Depends(get_db)):
    return builder.generate(db, data)


@router.post("/swap", response_model=QuestionOut)
def swap_question(data: SwapIn, db: Session = Depends(get_db)):
    return builder.swap(db, data)


# ---------------------------------------------------------------- CRUD đề
@router.get("", response_model=list[ExamSummary])
def list_exams(db: Session = Depends(get_db)):
    return svc.list_exams(db)


@router.get("/{exam_id}", response_model=ExamDetail)
def get_exam(exam_id: int, db: Session = Depends(get_db)):
    return svc.get_exam(db, exam_id)


@router.post("", response_model=ExamDetail, status_code=201)
def create_exam(data: ExamCreate, db: Session = Depends(get_db)):
    return svc.create_exam(db, data)


@router.delete("/{exam_id}")
def delete_exam(exam_id: int, db: Session = Depends(get_db)):
    svc.delete_exam(db, exam_id)
    return {"ok": True}


@router.put("/{exam_id}/settings", response_model=ExamDetail)
def update_settings(exam_id: int, data: ExamSettings, db: Session = Depends(get_db)):
    return svc.update_settings(db, exam_id, data)


@router.post("/{exam_id}/shuffle", response_model=ExamDetail)
def shuffle(exam_id: int, data: ShuffleIn, db: Session = Depends(get_db)):
    return svc.shuffle(db, exam_id, data)


# ---------------------------------------------------------------- xuất
@router.get("/{exam_id}/export.txt", response_class=PlainTextResponse)
def export_text(exam_id: int, with_answer: bool = False, db: Session = Depends(get_db)):
    return svc.export_text(db, exam_id, with_answer)


@router.get("/{exam_id}/export.docx")
def export_docx(exam_id: int, code: Optional[str] = None, db: Session = Depends(get_db)):
    """`code` = mã đề | 'goc' (mặc định) | 'dap-an'."""
    data, name = svc.export_docx(db, exam_id, code)
    return _download(data, name, DOCX_MIME)


@router.get("/{exam_id}/export.zip")
def export_zip(exam_id: int, db: Session = Depends(get_db)):
    data, name = svc.export_zip(db, exam_id)
    return _download(data, name, "application/zip")
