from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field

from backend.schemas.question import Level, OptionItem, QType

Provider = Literal["claude", "gemini"]
AiMode = Literal["equivalent", "harder", "convert", "custom"]


class AiSettingsOut(BaseModel):
    provider: Provider
    claude_model: str
    gemini_model: str
    anthropic_key_set: bool
    anthropic_key_hint: str  # "••••abcd" hoặc ""
    gemini_key_set: bool
    gemini_key_hint: str
    claude_models: list[str]
    gemini_models: list[str]


class AiSettingsIn(BaseModel):
    provider: Optional[Provider] = None
    claude_model: Optional[str] = Field(default=None, max_length=100)
    gemini_model: Optional[str] = Field(default=None, max_length=100)
    # None = giữ nguyên; chuỗi rỗng = xóa key
    anthropic_key: Optional[str] = Field(default=None, max_length=500)
    gemini_key: Optional[str] = Field(default=None, max_length=500)


class AiTestIn(BaseModel):
    provider: Provider


class AiTestOut(BaseModel):
    ok: bool
    message: str


class GenerateSimilarIn(BaseModel):
    question_id: int
    count: int = Field(default=2, ge=1, le=5)
    mode: AiMode = "equivalent"
    target_qtype: Optional[QType] = None  # dùng với mode="convert"
    instructions: str = Field(default="", max_length=2000)
    provider: Optional[Provider] = None  # None = nhà cung cấp mặc định


class AiDraft(BaseModel):
    qtype: QType
    level: Level
    content: str
    options: list[OptionItem] = []
    answer: str = ""
    solution: str = ""
    warnings: list[str] = []


class GenerateSimilarOut(BaseModel):
    provider: Provider
    model: str
    source_id: int
    node_id: int
    category: str
    items: list[AiDraft]
