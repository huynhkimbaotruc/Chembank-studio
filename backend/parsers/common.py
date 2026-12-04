"""Tiện ích dùng chung cho các parser import: thẻ metadata, chuẩn hóa giá trị, kiểm tra LaTeX."""
from __future__ import annotations

import re
import unicodedata
from dataclasses import asdict, dataclass, field
from typing import Optional

from backend.config import SHORT_ANSWER_MAX_LEN


@dataclass
class ParsedQuestion:
    index: int
    qtype: str = "MCQ"
    level: Optional[str] = None
    category: Optional[str] = None
    form_name: Optional[str] = None       # [Dạng: ...]
    node_path: Optional[str] = None       # [Mã nhánh: H10-C01-B01]
    node_id: Optional[int] = None
    smart_id: Optional[str] = None        # [ID: ...]
    content: str = ""
    options: list[dict] = field(default_factory=list)
    answer: str = ""
    solution: str = ""
    images: list[str] = field(default_factory=list)
    tags: str = ""
    source: str = ""
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def _fold(s: str) -> str:
    """Bỏ dấu tiếng Việt + viết thường để so khớp linh hoạt."""
    s = s.replace("đ", "d").replace("Đ", "D")
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn").lower().strip()


def norm_level(v: Optional[str]) -> Optional[str]:
    if not v:
        return None
    f = _fold(v).replace(" ", "")
    if f in ("nb", "nhanbiet", "biet"):
        return "NB"
    if f in ("th", "thonghieu", "hieu"):
        return "TH"
    if f in ("vdc", "vandungcao"):
        return "VDC"
    if f in ("vd", "vandung"):
        return "VD"
    return None


def norm_category(v: Optional[str]) -> Optional[str]:
    if not v:
        return None
    f = _fold(v).replace(" ", "")
    if f in ("lt", "lythuyet", "lithuyet"):
        return "LT"
    if f in ("bt", "baitap"):
        return "BT"
    return None


def norm_qtype(v: Optional[str]) -> Optional[str]:
    if not v:
        return None
    f = _fold(v).replace(" ", "").replace("-", "").replace("/", "")
    if f in ("mcq", "tn", "tracnghiem", "nhieuluachon", "tracnghiemnhieuluachon", "4luachon"):
        return "MCQ"
    if f in ("tf", "ds", "dungsai", "tracnghiemdungsai"):
        return "TF"
    if f in ("short", "tln", "traloingan", "tracnghiemtraloingan"):
        return "SHORT"
    if f in ("essay", "tl", "tuluan"):
        return "ESSAY"
    return None


TAG_RE = re.compile(r"\[\s*([^\[\]:]{1,30}?)\s*:\s*([^\[\]]*?)\s*\]")


def extract_tags(text: str, q: ParsedQuestion) -> str:
    """Đọc các thẻ [Khóa: Giá trị] đã biết, gỡ chúng khỏi văn bản."""

    def repl(m: re.Match) -> str:
        key, val = _fold(m.group(1)).replace(" ", ""), m.group(2).strip()
        if key == "id":
            q.smart_id = val.upper()
        elif key in ("mucdo", "md"):
            q.level = norm_level(val) or q.level
            if not norm_level(val):
                q.warnings.append(f"Không hiểu mức độ '{val}'.")
        elif key in ("loai", "phanloai"):
            q.category = norm_category(val) or q.category
        elif key == "dang":
            q.form_name = val
        elif key in ("dangthuc", "kieu", "hinhthuc"):
            q.qtype = norm_qtype(val) or q.qtype
        elif key in ("manhanh", "nhanh", "vitri"):
            q.node_path = val.upper()
        elif key in ("nguon", "source"):
            q.source = val
        elif key in ("tags", "tukhoa", "tag"):
            q.tags = val
        else:
            return m.group(0)  # thẻ không nhận ra -> giữ nguyên trong văn bản
        return ""

    return TAG_RE.sub(repl, text)


def latex_warnings(text: str, where: str) -> list[str]:
    """Kiểm tra cú pháp cơ bản: $ cân bằng, ngoặc nhọn cân bằng trong công thức."""
    if not text:
        return []
    out = []
    t = re.sub(r"\\\$", "", text)
    if t.count("$") % 2:
        out.append(f"{where}: số dấu $ bị lẻ (thiếu $ đóng/mở công thức).")
    for m in re.finditer(r"\$\$(.+?)\$\$|\$(.+?)\$", t, re.S):
        body = re.sub(r"\\[{}]", "", m.group(1) or m.group(2) or "")
        if body.count("{") != body.count("}"):
            out.append(f"{where}: ngoặc nhọn {{ }} không cân bằng trong ${(m.group(1) or m.group(2))[:40]}$.")
    return out


def finalize(q: ParsedQuestion) -> ParsedQuestion:
    """Chuẩn hóa & sinh cảnh báo sau khi parse xong một câu."""
    q.content = q.content.strip()
    q.solution = q.solution.strip()
    q.answer = q.answer.strip()
    for o in q.options:
        o["content"] = o.get("content", "").strip()

    if not q.content:
        q.warnings.append("Không có nội dung đề bài.")
    if q.level is None:
        q.level = "TH"
        q.warnings.append("Không ghi mức độ — tạm đặt Thông hiểu.")
    if q.category is None:
        # Đoán: trắc nghiệm/đúng-sai thường là Lý thuyết, trả lời ngắn/tự luận thường là Bài tập
        q.category = "BT" if q.qtype in ("SHORT", "ESSAY") else "LT"
    if q.qtype == "MCQ":
        if len(q.options) < 2:
            q.warnings.append(f"Chỉ tìm thấy {len(q.options)} phương án.")
        elif len(q.options) != 4:
            q.warnings.append(f"Có {len(q.options)} phương án (chuẩn là 4).")
        if not q.answer:
            q.warnings.append("Chưa xác định được đáp án đúng.")
    elif q.qtype == "TF":
        if len(q.options) != 4:
            q.warnings.append(f"Có {len(q.options)} mệnh đề (chuẩn là 4: a, b, c, d).")
        if all(o.get("is_true") is None for o in q.options):
            q.warnings.append("Chưa có đáp án Đúng/Sai cho các mệnh đề.")
        for o in q.options:
            if o.get("is_true") is None:
                o["is_true"] = False
    elif q.qtype == "SHORT":
        if not q.answer:
            q.warnings.append("Thiếu đáp số.")
        elif len(q.answer) > SHORT_ANSWER_MAX_LEN:
            q.warnings.append(f"Đáp số '{q.answer}' dài hơn {SHORT_ANSWER_MAX_LEN} ký tự (chuẩn THPT).")
    if q.qtype in ("SHORT", "ESSAY") and not q.solution:
        q.warnings.append("Chưa có lời giải / hướng dẫn chấm.")

    q.warnings += latex_warnings(q.content, "Đề bài")
    q.warnings += latex_warnings(q.solution, "Lời giải")
    for o in q.options:
        q.warnings += latex_warnings(o["content"], f"Phương án {o['label']}")
    return q
