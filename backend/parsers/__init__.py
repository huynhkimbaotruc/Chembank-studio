"""Parsers: chuyển dữ liệu thô (văn bản, file Word/Excel...) thành cấu trúc nội bộ.

Giai đoạn 1: `id_list` (tách danh sách Smart ID dán vào).
Giai đoạn sau: thêm `docx_parser.py`, `xlsx_parser.py` để nhập câu hỏi hàng loạt.
"""
from backend.parsers.id_list import looks_like_smart_id, parse_id_list

__all__ = ["parse_id_list", "looks_like_smart_id"]
