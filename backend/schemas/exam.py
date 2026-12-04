from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field

from backend.schemas.question import QuestionOut

QType = Literal["MCQ", "TF", "SHORT", "ESSAY"]
Level = Literal["NB", "TH", "VD", "VDC"]


class ExamSettings(BaseModel):
    so_gd: str = ""
    truong: str = ""
    ky_thi: str = ""
    mon: str = "HÓA HỌC"
    thoi_gian: str = ""
    nam_hoc: str = ""
    show_atomic_masses: bool = True
    atomic_masses: str = ""
    codes: list[str] = []
    shuffle_questions: bool = True
    shuffle_mcq_options: bool = True
    shuffle_tf_statements: bool = False


class ExamCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    description: str = ""
    question_ids: list[int] = Field(min_length=1)
    settings: Optional[ExamSettings] = None


class ExamSummary(BaseModel):
    id: int
    title: str
    description: str
    created_at: Optional[datetime]
    question_count: int
    variant_codes: list[str] = []


class VariantItem(BaseModel):
    part: int  # 1..4 = Phần I..IV
    number: int  # số thứ tự câu trong phần
    question_id: int
    order: list[str] = []  # nhãn gốc theo thứ tự mới (MCQ / TF)
    answer: str = ""


class ExamVariantOut(BaseModel):
    code: str
    created_at: Optional[datetime]
    items: list[VariantItem]


class ExamDetail(ExamSummary):
    questions: list[QuestionOut]
    settings: ExamSettings
    variants: list[ExamVariantOut] = []


class ShuffleIn(BaseModel):
    settings: ExamSettings
    seed: Optional[int] = None  # cùng seed + cùng mã đề => cùng kết quả


# ---------------------------------------------------------------- ma trận / đổi câu
class MatrixRow(BaseModel):
    node_id: int
    category: Optional[Literal["LT", "BT"]] = None
    level: Optional[Level] = None
    qtype: Optional[QType] = None
    count: int = Field(ge=0, le=200)


class MatrixIn(BaseModel):
    rows: list[MatrixRow]
    prefer_least_used: bool = True
    exclude_ids: list[int] = []


class MatrixRowResult(BaseModel):
    index: int
    requested: int
    available: int
    picked: int


class MatrixOut(BaseModel):
    questions: list[QuestionOut]
    rows: list[MatrixRowResult]


class AvailabilityOut(BaseModel):
    available: list[int]


class SwapIn(BaseModel):
    question_id: int
    exclude_ids: list[int] = []
    prefer_least_used: bool = True
