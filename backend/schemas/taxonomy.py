from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

Kind = Literal["LT", "BT"]


class NodeCreate(BaseModel):
    parent_id: Optional[int] = None
    name: str = Field(min_length=1, max_length=255)
    code: str = Field(min_length=1, max_length=16)
    kind: Optional[Kind] = None


class NodeUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    code: Optional[str] = Field(default=None, min_length=1, max_length=16)
    kind: Optional[Kind] = None
    # Khi đổi mã viết tắt: có cập nhật Smart ID (dạng tự động) của câu hỏi trong nhánh không
    update_smart_ids: bool = False


class ReorderIn(BaseModel):
    parent_id: Optional[int] = None
    ordered_ids: list[int]


class NodeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    parent_id: Optional[int]
    level: int
    name: str
    code: str
    kind: Optional[str]
    sort_order: int


class TreeNodeOut(NodeOut):
    question_count: int = 0
    path_code: str = ""
    children: list["TreeNodeOut"] = []


class TreeOut(BaseModel):
    total_questions: int
    nodes: list[TreeNodeOut]


class NextSmartIdOut(BaseModel):
    prefix: str
    seq: int
    smart_id: str
    category: Optional[str]


TreeNodeOut.model_rebuild()
