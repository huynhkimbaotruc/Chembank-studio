"""Đọc file JSON thành danh sách câu hỏi.

Chấp nhận `[ {...}, ... ]` hoặc `{"questions": [ ... ]}`. Mỗi câu (khóa tiếng Anh hoặc tiếng Việt):
  content|noi_dung (bắt buộc), qtype|dang_thuc, level|muc_do, category|loai,
  options|phuong_an  (list chuỗi cho MCQ, hoặc list {label, content, is_true}),
  answer|dap_an, solution|loi_giai, tags, source|nguon, smart_id|id, form|dang, node_path|ma_nhanh
Với câu Đúng/Sai có thể dùng `answer: "ĐSĐS"` thay cho is_true.
"""
from __future__ import annotations

import json
from typing import Any

from backend.parsers.common import ParsedQuestion, finalize, norm_category, norm_level, norm_qtype
from backend.parsers.docx_parser import _tf_from_answer


def _get(d: dict, *keys: str, default: Any = None) -> Any:
    for k in keys:
        if k in d and d[k] is not None:
            return d[k]
    return default


def _options(raw: Any, qtype: str) -> list[dict]:
    if not isinstance(raw, list):
        return []
    labels = "ABCD" if qtype == "MCQ" else "abcd"
    out = []
    for i, item in enumerate(raw):
        if isinstance(item, str):
            out.append({"label": labels[i] if i < 4 else str(i + 1), "content": item})
        elif isinstance(item, dict):
            o = {
                "label": str(item.get("label") or (labels[i] if i < 4 else i + 1)),
                "content": str(_get(item, "content", "noi_dung", "text", default="")),
            }
            if qtype == "TF":
                val = _get(item, "is_true", "dung", "correct")
                o["is_true"] = None if val is None else bool(val)
            out.append(o)
    return out


def parse_json(data: bytes) -> tuple[list[ParsedQuestion], list[str]]:
    try:
        payload = json.loads(data.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        return [], [f"File JSON không hợp lệ: {e}"]
    items = payload.get("questions") if isinstance(payload, dict) else payload
    if not isinstance(items, list):
        return [], ["JSON phải là một danh sách câu hỏi hoặc có khóa 'questions'."]

    out: list[ParsedQuestion] = []
    general: list[str] = []
    for i, it in enumerate(items, start=1):
        if not isinstance(it, dict):
            general.append(f"Phần tử thứ {i} không phải object — bỏ qua.")
            continue
        raw_type = _get(it, "qtype", "dang_thuc", "type")
        options_raw = _get(it, "options", "phuong_an")
        qtype = norm_qtype(raw_type) if raw_type else None
        if not qtype:
            if isinstance(options_raw, list) and options_raw and isinstance(options_raw[0], dict) and "is_true" in options_raw[0]:
                qtype = "TF"
            elif isinstance(options_raw, list) and options_raw:
                qtype = "MCQ"
            else:
                qtype = "SHORT" if str(_get(it, "answer", "dap_an", default="")).strip() else "ESSAY"
        q = ParsedQuestion(
            index=int(_get(it, "index", "stt", default=i)),
            qtype=qtype,
            level=norm_level(_get(it, "level", "muc_do")),
            category=norm_category(_get(it, "category", "loai")),
            form_name=_get(it, "form", "dang", "form_name"),
            node_path=(str(_get(it, "node_path", "ma_nhanh", default="")).upper() or None),
            smart_id=(str(_get(it, "smart_id", "id", default="")).upper() or None),
            content=str(_get(it, "content", "noi_dung", default="")),
            options=_options(options_raw, qtype),
            answer=str(_get(it, "answer", "dap_an", default="")),
            solution=str(_get(it, "solution", "loi_giai", default="")),
            tags=str(_get(it, "tags", "tu_khoa", default="")),
            source=str(_get(it, "source", "nguon", default="")),
        )
        if raw_type and not norm_qtype(raw_type):
            q.warnings.append(f"Không hiểu dạng thức '{raw_type}', đã đoán là {qtype}.")
        if qtype == "TF" and q.answer and all(o.get("is_true") is None for o in q.options):
            truth = _tf_from_answer(q.answer)
            for o in q.options:
                o["is_true"] = truth.get(o["label"])
            q.answer = ""
        if qtype == "MCQ":
            q.answer = q.answer.strip().upper()[:1]
        out.append(finalize(q))
    return out, general
