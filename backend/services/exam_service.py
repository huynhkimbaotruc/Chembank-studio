"""Nghiệp vụ đề thi: lưu giỏ đề thành đề gốc, thiết lập xuất đề, trộn mã đề, xuất văn bản / Word / zip.

"Đã dùng: X lần" của câu hỏi = số đề gốc khác nhau chứa câu đó (tính động từ `exam_questions`),
nên lưu một đề làm số lần dùng của mỗi câu +1 và ghi vào lịch sử sử dụng. Các mã đề trộn từ cùng
một đề gốc KHÔNG cộng thêm (cùng một lần sử dụng).
"""
from __future__ import annotations

from typing import Optional

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.config import DEFAULT_EXAM_SETTINGS
from backend.exporters import export_exam_text
from backend.models import Exam, ExamQuestion, ExamVariant, Question
from backend.schemas import ExamCreate, ExamSettings, ShuffleIn
from backend.services import shuffle_service
from backend.services.question_service import serialize_many


def settings_of(exam: Exam) -> dict:
    merged = dict(DEFAULT_EXAM_SETTINGS)
    merged.update({k: v for k, v in (exam.settings or {}).items() if k in merged})
    return merged


def _summary(exam: Exam, count: int) -> dict:
    return {
        "id": exam.id,
        "title": exam.title,
        "description": exam.description or "",
        "created_at": exam.created_at,
        "question_count": count,
        "variant_codes": [v.code for v in exam.variants],
    }


def list_exams(db: Session) -> list[dict]:
    rows = db.execute(
        select(Exam, func.count(ExamQuestion.id))
        .outerjoin(ExamQuestion, ExamQuestion.exam_id == Exam.id)
        .group_by(Exam.id)
        .order_by(Exam.created_at.desc(), Exam.id.desc())
    ).all()
    return [_summary(exam, cnt) for exam, cnt in rows]


def _get(db: Session, exam_id: int) -> Exam:
    exam = db.get(Exam, exam_id)
    if exam is None:
        raise HTTPException(404, "Không tìm thấy đề thi.")
    return exam


def get_exam(db: Session, exam_id: int) -> dict:
    exam = _get(db, exam_id)
    questions = [item.question for item in exam.items]
    out = _summary(exam, len(questions))
    out["questions"] = serialize_many(db, questions)
    out["settings"] = settings_of(exam)
    out["variants"] = [{"code": v.code, "created_at": v.created_at, "items": v.layout} for v in exam.variants]
    return out


def create_exam(db: Session, data: ExamCreate) -> dict:
    ids = list(dict.fromkeys(data.question_ids))  # bỏ trùng, giữ thứ tự
    existing = set(db.scalars(select(Question.id).where(Question.id.in_(ids))).all())
    missing = [i for i in ids if i not in existing]
    if missing:
        raise HTTPException(400, f"Không tìm thấy câu hỏi id: {missing}")
    exam = Exam(
        title=data.title.strip(),
        description=data.description.strip(),
        settings=data.settings.model_dump() if data.settings else None,
    )
    exam.items = [ExamQuestion(question_id=qid, position=i) for i, qid in enumerate(ids)]
    db.add(exam)
    db.commit()
    return get_exam(db, exam.id)


def delete_exam(db: Session, exam_id: int) -> None:
    db.delete(_get(db, exam_id))
    db.commit()


def update_settings(db: Session, exam_id: int, settings: ExamSettings) -> dict:
    exam = _get(db, exam_id)
    data = settings.model_dump()
    data["codes"] = shuffle_service.parse_codes(data.get("codes") or [])
    exam.settings = data
    db.commit()
    return get_exam(db, exam_id)


def shuffle(db: Session, exam_id: int, data: ShuffleIn) -> dict:
    """Lưu thiết lập + trộn lại toàn bộ mã đề (thay các mã cũ)."""
    exam = _get(db, exam_id)
    settings = data.settings.model_dump()
    codes = shuffle_service.parse_codes(settings.get("codes") or [])
    if not codes:
        raise HTTPException(422, "Hãy nhập ít nhất một mã đề (VD: 101, 102, 103, 104).")
    settings["codes"] = codes
    questions = [item.question for item in exam.items]
    variants = shuffle_service.build_variants(questions, codes, settings, data.seed)
    exam.settings = settings
    exam.variants.clear()
    db.flush()  # xóa mã cũ trước để không vướng ràng buộc UNIQUE(exam_id, code)
    exam.variants.extend(ExamVariant(code=code, layout=layout) for code, layout in variants.items())
    db.commit()
    return get_exam(db, exam_id)


def export_text(db: Session, exam_id: int, with_answer: bool) -> str:
    return export_exam_text(_get(db, exam_id), with_answer=with_answer)


# ---------------------------------------------------------------- Word
def _export_context(db: Session, exam_id: int):
    exam = _get(db, exam_id)
    questions = [item.question for item in exam.items]
    if not questions:
        raise HTTPException(400, "Đề thi chưa có câu hỏi.")
    qmap = {q.id: q for q in questions}
    original = shuffle_service.build_layout(questions)
    variants = {v.code: v.layout for v in exam.variants}
    return exam, settings_of(exam), original, variants, qmap


def export_docx(db: Session, exam_id: int, code: Optional[str]) -> tuple[bytes, str]:
    from backend.exporters.docx_exporter import build_answer_docx, build_exam_docx, slugify

    exam, settings, original, variants, qmap = _export_context(db, exam_id)
    slug = slugify(exam.title)
    if code in (None, "", "goc"):
        return build_exam_docx(exam.title, settings, original, qmap, None), f"{slug}_De_goc.docx"
    if code == "dap-an":
        return build_answer_docx(exam.title, settings, original, variants, qmap), f"{slug}_Dap_an_va_HDG.docx"
    if code not in variants:
        raise HTTPException(404, f"Chưa có mã đề {code}. Hãy bấm “Trộn đề” trước.")
    return build_exam_docx(exam.title, settings, variants[code], qmap, code), f"{slug}_Ma_de_{code}.docx"


def export_zip(db: Session, exam_id: int) -> tuple[bytes, str]:
    from backend.exporters.docx_exporter import build_zip, slugify

    exam, settings, original, variants, qmap = _export_context(db, exam_id)
    return build_zip(exam.title, settings, original, variants, qmap), f"{slugify(exam.title)}.zip"
