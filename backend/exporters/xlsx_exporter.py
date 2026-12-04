"""GĐ5: xuất kho câu hỏi ra Excel — mỗi Chương một sheet, kèm sheet Tổng quan."""
from __future__ import annotations

import io
import re
from collections import OrderedDict
from datetime import datetime

from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from backend.models import Question, TaxonomyNode

QTYPE_NAMES = {"MCQ": "Nhiều lựa chọn", "TF": "Đúng – Sai", "SHORT": "Trả lời ngắn", "ESSAY": "Tự luận"}
LEVEL_NAMES = {"NB": "Nhận biết", "TH": "Thông hiểu", "VD": "Vận dụng", "VDC": "Vận dụng cao"}
CAT_NAMES = {"LT": "Lý thuyết", "BT": "Bài tập"}
COLUMNS = [
    ("Smart ID", 24), ("Khối", 16), ("Chương", 26), ("Bài", 26), ("Dạng câu hỏi", 24), ("Lý thuyết/Bài tập", 11),
    ("Dạng thức", 14), ("Mức độ", 12), ("Nội dung câu hỏi", 60), ("Các phương án", 45), ("Đáp án", 12),
    ("Lời giải chi tiết", 60), ("Số lần đã dùng", 9),
]
MAX_CELL = 32000
HEAD_FILL = PatternFill("solid", fgColor="1E3A5F")
HEAD_FONT = Font(bold=True, color="FFFFFF")
THIN = Side(style="thin", color="CBD5E1")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
WRAP = Alignment(wrap_text=True, vertical="top")
_SHEET_BAD = re.compile(r"[\[\]:*?/\\]")


def _clean(v) -> str:
    s = ILLEGAL_CHARACTERS_RE.sub("", str(v or ""))
    return s if len(s) <= MAX_CELL else s[:MAX_CELL] + " …[bị cắt do giới hạn ô Excel]"


def options_text(q: Question) -> str:
    opts = [o for o in q.options or [] if isinstance(o, dict)]
    if q.qtype == "MCQ":
        return "\n".join(f"{o.get('label', '')}. {o.get('content', '')}" for o in opts)
    if q.qtype == "TF":
        return "\n".join(f"{o.get('label', '')}) {o.get('content', '')} [{'Đ' if o.get('is_true') else 'S'}]" for o in opts)
    return ""


def answer_text(q: Question) -> str:
    if q.qtype == "TF":
        return "".join("Đ" if o.get("is_true") else "S" for o in q.options or [] if isinstance(o, dict))
    return q.answer or ""


def _sheet_name(base: str, used: set[str]) -> str:
    name = _SHEET_BAD.sub(" ", base).strip()[:31] or "Sheet"
    cand, n = name, 2
    while cand.lower() in used:
        suffix = f" ({n})"
        cand = name[: 31 - len(suffix)] + suffix
        n += 1
    used.add(cand.lower())
    return cand


def _header(ws, titles: list[tuple[str, int]]) -> None:
    ws.append([t for t, _w in titles])
    for i, (_t, w) in enumerate(titles, 1):
        c = ws.cell(row=1, column=i)
        c.fill, c.font, c.border = HEAD_FILL, HEAD_FONT, BORDER
        c.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.row_dimensions[1].height = 30
    ws.freeze_panes = "B2"


def build_xlsx(questions: list[Question], paths: dict[int, list[TaxonomyNode]], usage: dict[int, int], title: str) -> bytes:
    """`paths[node_id]` = các nút từ gốc tới nút của câu hỏi."""
    groups: "OrderedDict[tuple, dict]" = OrderedDict()
    for q in questions:
        path = [n for n in paths[q.node_id] if not n.kind]  # bỏ nút LT/BT
        key_nodes = path[:2] if len(path) >= 2 else path[:1]
        key = tuple(n.id for n in key_nodes)
        g = groups.setdefault(key, {"nodes": key_nodes, "rows": []})
        g["rows"].append((q, path))

    wb = Workbook()
    summary = wb.active
    summary.title = "Tổng quan"
    used_names = {"tổng quan"}
    _header(summary, [("Sheet", 34), ("Khối", 22), ("Chương", 40), ("Số câu", 9)] + [(LEVEL_NAMES[k], 12) for k in LEVEL_NAMES]
            + [("Lý thuyết", 10), ("Bài tập", 10), ("Chưa dùng", 10)])
    summary.freeze_panes = "A2"

    for g in groups.values():
        nodes = g["nodes"]
        base = "-".join(n.code for n in nodes) + " " + (nodes[-1].name if nodes else "")
        ws = wb.create_sheet(_sheet_name(base, used_names))
        _header(ws, COLUMNS)
        for q, path in g["rows"]:
            names = [n.name for n in path] + [""] * 4
            ws.append([
                q.smart_id, names[0], names[1], names[2], names[3], CAT_NAMES.get(q.category, q.category),
                QTYPE_NAMES.get(q.qtype, q.qtype), LEVEL_NAMES.get(q.level, q.level), _clean(q.content),
                _clean(options_text(q)), _clean(answer_text(q)), _clean(q.solution), usage.get(q.id, 0),
            ])
        for row in ws.iter_rows(min_row=2):
            for c in row:
                c.alignment, c.border = WRAP, BORDER
        ws.auto_filter.ref = f"A1:{get_column_letter(len(COLUMNS))}{ws.max_row}"

        rows = [q for q, _p in g["rows"]]
        summary.append([
            ws.title, nodes[0].name if nodes else "", nodes[1].name if len(nodes) > 1 else "", len(rows),
            *[sum(1 for q in rows if q.level == k) for k in LEVEL_NAMES],
            sum(1 for q in rows if q.category == "LT"), sum(1 for q in rows if q.category == "BT"),
            sum(1 for q in rows if not usage.get(q.id)),
        ])
        summary.cell(row=summary.max_row, column=1).hyperlink = f"#'{ws.title}'!A1"
        summary.cell(row=summary.max_row, column=1).font = Font(color="1D4ED8", underline="single")

    n = summary.max_row
    summary.append(["TỔNG CỘNG", "", "", *[f"=SUM({get_column_letter(c)}2:{get_column_letter(c)}{n})" for c in range(4, 12)]])
    for c in summary[summary.max_row]:
        c.font = Font(bold=True)
    summary.append([])
    summary.append([f"{title} — xuất từ ChemBank Studio lúc {datetime.now():%d/%m/%Y %H:%M}"])
    summary.append(["Công thức giữ nguyên dạng LaTeX ($…$, \\ce{…}); ảnh ghi dạng ![](tên_file) trong thư mục data/images."])

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
