"""Exporters: xuất đề thi ra các định dạng.

- `text_exporter`: văn bản thuần / LaTeX thô (sao chép nhanh).
- `docx_exporter`: Word với công thức Equation gốc (OMML), dùng `omml.py` + `mhchem.py`.
  (import trực tiếp `backend.exporters.docx_exporter` để không nạp python-docx khi không cần)
"""
from backend.exporters.text_exporter import export_exam_text

__all__ = ["export_exam_text"]
