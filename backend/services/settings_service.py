"""Đọc/ghi bảng `settings` (khóa/giá trị) và cấu hình AI.

API key được lưu thuần văn bản trong chembank.db (ứng dụng chạy cục bộ, 1 người dùng)
nhưng không bao giờ trả nguyên văn ra API: chỉ trả cờ `*_key_set` và 4 ký tự cuối.
"""
from __future__ import annotations

from typing import Optional

from fastapi import HTTPException
from sqlalchemy.orm import Session

from backend.config import (
    AI_PROVIDERS,
    CLAUDE_MODEL_SUGGESTIONS,
    DEFAULT_AI_SETTINGS,
    GEMINI_MODEL_SUGGESTIONS,
)
from backend.models import Setting
from backend.schemas import AiSettingsIn

K_PROVIDER = "ai.provider"
K_CLAUDE_MODEL = "ai.claude_model"
K_GEMINI_MODEL = "ai.gemini_model"
K_ANTHROPIC_KEY = "ai.anthropic_key"
K_GEMINI_KEY = "ai.gemini_key"


def get_value(db: Session, key: str, default: str = "") -> str:
    row = db.get(Setting, key)
    return row.value if row is not None else default


def set_value(db: Session, key: str, value: str) -> None:
    row = db.get(Setting, key)
    if row is None:
        db.add(Setting(key=key, value=value))
    else:
        row.value = value


def delete_value(db: Session, key: str) -> None:
    row = db.get(Setting, key)
    if row is not None:
        db.delete(row)


def _hint(secret: str) -> str:
    return f"••••{secret[-4:]}" if len(secret) >= 8 else ("••••" if secret else "")


def get_ai_settings(db: Session) -> dict:
    ak = get_value(db, K_ANTHROPIC_KEY)
    gk = get_value(db, K_GEMINI_KEY)
    return {
        "provider": get_value(db, K_PROVIDER, DEFAULT_AI_SETTINGS["provider"]),
        "claude_model": get_value(db, K_CLAUDE_MODEL, DEFAULT_AI_SETTINGS["claude_model"]),
        "gemini_model": get_value(db, K_GEMINI_MODEL, DEFAULT_AI_SETTINGS["gemini_model"]),
        "anthropic_key_set": bool(ak),
        "anthropic_key_hint": _hint(ak),
        "gemini_key_set": bool(gk),
        "gemini_key_hint": _hint(gk),
        "claude_models": CLAUDE_MODEL_SUGGESTIONS,
        "gemini_models": GEMINI_MODEL_SUGGESTIONS,
    }


def _clean_model(name: Optional[str]) -> Optional[str]:
    if name is None:
        return None
    name = name.strip()
    if not name or any(c.isspace() for c in name):
        raise HTTPException(422, "Tên model không hợp lệ (không được rỗng hoặc chứa khoảng trắng).")
    return name


def _clean_key(key: str) -> str:
    key = key.strip()
    if key and (len(key) < 10 or any(c.isspace() for c in key)):
        raise HTTPException(422, "API key không hợp lệ.")
    return key


def update_ai_settings(db: Session, data: AiSettingsIn) -> dict:
    if data.provider is not None:
        if data.provider not in AI_PROVIDERS:
            raise HTTPException(422, "Nhà cung cấp không hợp lệ.")
        set_value(db, K_PROVIDER, data.provider)
    if (m := _clean_model(data.claude_model)) is not None:
        set_value(db, K_CLAUDE_MODEL, m)
    if (m := _clean_model(data.gemini_model)) is not None:
        set_value(db, K_GEMINI_MODEL, m)
    for raw, key in ((data.anthropic_key, K_ANTHROPIC_KEY), (data.gemini_key, K_GEMINI_KEY)):
        if raw is None:
            continue
        cleaned = _clean_key(raw)
        if cleaned:
            set_value(db, key, cleaned)
        else:
            delete_value(db, key)
    db.commit()
    return get_ai_settings(db)


def credentials(db: Session, provider: str) -> tuple[str, str]:
    """(api_key, model) cho nhà cung cấp; 400 nếu chưa nhập key."""
    if provider == "claude":
        key = get_value(db, K_ANTHROPIC_KEY)
        model = get_value(db, K_CLAUDE_MODEL, DEFAULT_AI_SETTINGS["claude_model"])
        name = "Claude (Anthropic)"
    else:
        key = get_value(db, K_GEMINI_KEY)
        model = get_value(db, K_GEMINI_MODEL, DEFAULT_AI_SETTINGS["gemini_model"])
        name = "Gemini (Google AI)"
    if not key:
        raise HTTPException(400, f"Chưa nhập API key cho {name}. Vào trang “Cài đặt AI” để nhập.")
    return key, model
