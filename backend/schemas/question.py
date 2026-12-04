from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field

QType = Literal["MCQ", "TF", "SHORT", "ESSAY"]
Level = Literal["NB", "TH", "VD", "VDC"]
Category = Literal["LT", "BT"]


class OptionItem(BaseModel):
    label: str
    content: str = ""
    is_true: Optional[bool] = None  # chỉ dùng cho câu Đúng/Sai


class QuestionBase(BaseModel):
    node_id: int
    qtype: QType
    level: Level
    category: Optional[Category] = None
    content: str = Field(min_length=1)
    options: list[OptionItem] = []
    answer: str = ""
    solution: str = ""
    images: list[str] = []
    tags: str = ""
    source: str = ""


class QuestionCreate(QuestionBase):
    # Bỏ trống => hệ thống tự cấp Smart ID
    smart_id: Optional[str] = None


class QuestionUpdate(QuestionBase):
    # Bỏ trống => giữ ID hiện tại (hoặc tự cấp lại nếu đổi nút phân loại)
    smart_id: Optional[str] = None


class QuestionOut(BaseModel):
    id: int
    smart_id: str
    seq: int
    node_id: int
    node_path: list[str]
    node_path_code: str
    qtype: str
    level: str
    category: str
    content: str
    options: list[OptionItem]
    answer: str
    solution: str
    images: list[str]
    tags: str
    source: str
    usage_count: int
    created_at: Optional[datetime]
    updated_at: Optional[datetime]


class UsageItem(BaseModel):
    exam_id: int
    title: str
    created_at: Optional[datetime]


class QuestionDetail(QuestionOut):
    usage_history: list[UsageItem] = []


class QuestionPage(BaseModel):
    items: list[QuestionOut]
    total: int
    page: int
    page_size: int


class ResolveIdsIn(BaseModel):
    text: str


class ResolveIdsOut(BaseModel):
    found: list[QuestionOut]
    missing: list[str]
