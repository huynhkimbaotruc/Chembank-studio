"""Cấp phát & kiểm tra Smart Question ID.

Định dạng chuẩn: [Mã các cấp nối bằng '-']-[STT 4 chữ số]
VD: H11-C02-B03-D01-LT-0001,  HSG-DH-D02-BT-0015
"""
from __future__ import annotations

import re

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.models import Question
from backend.services.taxonomy_service import NodeMap, prefix_of

CUSTOM_ID_RE = re.compile(r"^[A-Z0-9]+(?:-[A-Z0-9]+)*$")
TRAILING_SEQ_RE = re.compile(r"-(\d+)$")


def format_id(prefix: str, seq: int) -> str:
    return f"{prefix}-{seq:04d}"


def next_smart_id(db: Session, node_id: int, nodes: NodeMap) -> tuple[str, int, str]:
    prefix = prefix_of(node_id, nodes)
    max_seq = db.scalar(select(func.max(Question.seq)).where(Question.node_id == node_id)) or 0
    seq = max_seq + 1
    while db.scalar(select(Question.id).where(Question.smart_id == format_id(prefix, seq))):
        seq += 1
    return prefix, seq, format_id(prefix, seq)


def validate_custom_id(db: Session, raw: str, exclude_question_id: int | None = None) -> tuple[str, int]:
    sid = (raw or "").strip().upper()
    if not CUSTOM_ID_RE.match(sid) or len(sid) > 64:
        raise HTTPException(422, "Smart ID chỉ gồm A-Z, 0-9 và dấu '-' (VD: H10-C01-B01-D01-LT-0001).")
    stmt = select(Question.id).where(Question.smart_id == sid)
    if exclude_question_id is not None:
        stmt = stmt.where(Question.id != exclude_question_id)
    if db.scalar(stmt):
        raise HTTPException(409, f"Smart ID '{sid}' đã tồn tại.")
    m = TRAILING_SEQ_RE.search(sid)
    return sid, int(m.group(1)) if m else 0
