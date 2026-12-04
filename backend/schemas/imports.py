from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field

from backend.schemas.question import Category, Level, OptionItem, QType


class ParsedItem(BaseModel):
    index: int
    qtype: str
    level: Optional[str] = None
    category: Optional[str] = None
    form_name: Optional[str] = None
    node_path: Optional[str] = None
    node_id: Optional[int] = None
    smart_id: Optional[str] = None
    content: str = ""
    options: list[OptionItem] = []
    answer: str = ""
    solution: str = ""
    images: list[str] = []
    tags: str = ""
    source: str = ""
    warnings: list[str] = []


class ParseOut(BaseModel):
    source_name: str
    format: str
    items: list[ParsedItem]
    warnings: list[str]


class CommitItem(BaseModel):
    key: int  # chỉ số trong lô (để báo lỗi đúng câu)
    node_id: int
    form_name: Optional[str] = None
    qtype: QType
    level: Level
    category: Category
    content: str = Field(min_length=1)
    options: list[OptionItem] = []
    answer: str = ""
    solution: str = ""
    images: list[str] = []
    tags: str = ""
    source: str = ""
    smart_id: Optional[str] = None


class CommitIn(BaseModel):
    items: list[CommitItem] = Field(min_length=1)


class CommitResult(BaseModel):
    key: int
    id: int
    smart_id: str


class CommitError(BaseModel):
    key: int
    message: str


class CommitOut(BaseModel):
    created: list[CommitResult]
    errors: list[CommitError]
