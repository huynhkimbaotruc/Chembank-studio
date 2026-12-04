"""Trộn đề theo cấu trúc đề thi tốt nghiệp THPT từ 2025.

- Nhóm câu theo phần: I (MCQ) -> II (Đúng/Sai) -> III (Trả lời ngắn) -> IV (Tự luận).
- Đảo thứ tự câu trong nội bộ từng phần; số thứ tự câu đánh lại từ 1 trong mỗi phần.
- Phần I: đảo 4 phương án A–D (trừ câu có phương án kiểu "Cả A và B", "Tất cả đều đúng"…).
- Phần II: tùy chọn đảo 4 ý a–d.
Kết quả là `layout` thuần dữ liệu (JSON) để lưu vào `exam_variants` và dùng cho exporter.
"""
from __future__ import annotations

import random
import re
import unicodedata
from typing import Optional

from fastapi import HTTPException

from backend.config import MAX_EXAM_CODES
from backend.models import Question

PART_OF = {"MCQ": 1, "TF": 2, "SHORT": 3, "ESSAY": 4}
PART_NAMES = {1: "I", 2: "II", 3: "III", 4: "IV"}
MCQ_LABELS = "ABCDEFGH"
TF_LABELS = "abcdefgh"

_CODE_RE = re.compile(r"^[A-Za-z0-9]{1,8}$")


def _fold(s: str) -> str:
    s = unicodedata.normalize("NFD", s or "")
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return s.replace("đ", "d").replace("Đ", "D").lower()


# Phương án tham chiếu đến phương án khác -> không được đảo
_LOCK_RE = re.compile(
    r"\b(ca|chi)\s+[a-d]\s*(,|va)\s*[a-d]\b|tat ca|deu dung|deu sai|ca hai|ca ba|ca bon|khong co (phuong an|dap an|chat)|\b[a-d]\s+va\s+[a-d]\b"
)


def mcq_locked(q: Question) -> bool:
    return any(_LOCK_RE.search(_fold(o.get("content", ""))) for o in q.options or [])


def parse_codes(codes: list[str]) -> list[str]:
    out: list[str] = []
    for raw in codes:
        for c in re.split(r"[\s,;]+", raw or ""):
            c = c.strip()
            if not c:
                continue
            if not _CODE_RE.match(c):
                raise HTTPException(422, f"Mã đề “{c}” không hợp lệ (chỉ gồm chữ/số, tối đa 8 ký tự).")
            if c not in out:
                out.append(c)
    if len(out) > MAX_EXAM_CODES:
        raise HTTPException(422, f"Tối đa {MAX_EXAM_CODES} mã đề mỗi lần trộn.")
    return out


def _item(q: Question, part: int, number: int, order: list[str]) -> dict:
    if q.qtype == "MCQ":
        orig = (q.answer or "").strip().upper()
        answer = MCQ_LABELS[order.index(orig)] if orig in order else orig
    elif q.qtype == "TF":
        truth = {o.get("label"): bool(o.get("is_true")) for o in q.options or []}
        answer = "".join("Đ" if truth.get(lbl) else "S" for lbl in order)
    else:
        answer = q.answer or ""
    return {"part": part, "number": number, "question_id": q.id, "order": order, "answer": answer}


def _labels(q: Question) -> list[str]:
    return [str(o.get("label", "")) for o in q.options or []] if q.qtype in ("MCQ", "TF") else []


def build_layout(
    questions: list[Question],
    *,
    shuffle_questions: bool = False,
    shuffle_mcq_options: bool = False,
    shuffle_tf_statements: bool = False,
    rng: Optional[random.Random] = None,
) -> list[dict]:
    """Bố cục một mã đề. Không truyền tùy chọn trộn => bố cục đề gốc (nhóm theo phần, giữ thứ tự)."""
    rng = rng or random.Random()
    out: list[dict] = []
    for qtype, part in PART_OF.items():
        group = [q for q in questions if q.qtype == qtype]
        if shuffle_questions:
            rng.shuffle(group)
        for n, q in enumerate(group, start=1):
            order = _labels(q)
            if qtype == "MCQ" and shuffle_mcq_options and not mcq_locked(q):
                rng.shuffle(order)
            elif qtype == "TF" and shuffle_tf_statements:
                rng.shuffle(order)
            out.append(_item(q, part, n, order))
    return out


def build_variants(questions: list[Question], codes: list[str], settings: dict, seed: Optional[int]) -> dict[str, list[dict]]:
    base_seed = seed if seed is not None else random.SystemRandom().randrange(1 << 30)
    variants: dict[str, list[dict]] = {}
    for code in codes:
        rng = random.Random(f"{base_seed}:{code}")
        variants[code] = build_layout(
            questions,
            shuffle_questions=bool(settings.get("shuffle_questions", True)),
            shuffle_mcq_options=bool(settings.get("shuffle_mcq_options", True)),
            shuffle_tf_statements=bool(settings.get("shuffle_tf_statements", False)),
            rng=rng,
        )
    return variants
