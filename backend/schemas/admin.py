"""GĐ5: dữ liệu vào của trang Quản trị (dữ liệu ra là dict, kiểu tương ứng ở frontend/src/types)."""
from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class OptimizeImagesIn(BaseModel):
    dry_run: bool = False
    max_width: int = Field(1200, ge=400, le=4000)


class OrphanDeleteIn(BaseModel):
    names: list[str] = Field(default_factory=list, max_length=100000)


class ArchiveIn(BaseModel):
    node_id: Optional[int] = None
    school_year: Optional[str] = Field(None, pattern=r"^\d{4}-\d{4}$")
    remove: bool = False
    keep_used: bool = True


class JobOut(BaseModel):
    id: str
    kind: str
    title: str
    status: str
    done: int
    total: int
    message: str
    result: dict
    error: Optional[str] = None
    elapsed: float
