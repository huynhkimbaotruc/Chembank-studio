"""Tách danh sách Smart ID do giáo viên dán vào (phân cách bởi dấu phẩy, chấm phẩy,
khoảng trắng hoặc xuống dòng)."""
from __future__ import annotations

import re

_SPLIT_RE = re.compile(r"[,;\s]+")
# Một token "trông giống" Smart ID: ít nhất 2 cụm chữ/số nối bằng dấu gạch ngang
_ID_TOKEN_RE = re.compile(r"^[A-Z0-9]+(?:-[A-Z0-9]+)+$")


def parse_id_list(text: str) -> list[str]:
    """Trả về danh sách ID (đã viết hoa, bỏ trùng, giữ thứ tự)."""
    seen: set[str] = set()
    result: list[str] = []
    for raw in _SPLIT_RE.split(text or ""):
        token = raw.strip().strip("\"'[]()").upper()
        if token and token not in seen:
            seen.add(token)
            result.append(token)
    return result


def looks_like_smart_id(token: str) -> bool:
    return bool(_ID_TOKEN_RE.match(token.strip().upper()))
