"""GĐ5: xuất một Chương / Chuyên đề thành tài liệu Word hoàn chỉnh.

Bố cục: Trang bìa → A. Câu hỏi lý thuyết (theo Dạng) → B. Các dạng bài tập (theo Dạng)
→ Đáp án (bảng) → Hướng dẫn giải chi tiết. Công thức là Equation gốc (OMML) như đề thi.
"""
from __future__ import annotations

from collections import OrderedDict
from datetime import datetime
from typing import Optional

from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from backend.exporters.docx_exporter import FONT, TEXT_W, DocBuilder, _fmt, _set_cell_border, _shade
from backend.models import Question, TaxonomyNode

QTYPE_ORDER = {"MCQ": 0, "TF": 1, "SHORT": 2, "ESSAY": 3}
QTYPE_HEAD = {
    "MCQ": "Trắc nghiệm nhiều phương án lựa chọn",
    "TF": "Trắc nghiệm đúng sai",
    "SHORT": "Trắc nghiệm trả lời ngắn",
    "ESSAY": "Tự luận",
}
LEVEL_NAMES = {"NB": "Nhận biết", "TH": "Thông hiểu", "VD": "Vận dụng", "VDC": "Vận dụng cao"}
BRAND = RGBColor(0x1E, 0x3A, 0x5F)
GRAY = RGBColor(0x8A, 0x94, 0xA6)


def _style_headings(b: DocBuilder) -> None:
    for name, size in (("Heading 1", 15), ("Heading 2", 13), ("Heading 3", 12)):
        try:
            st = b.doc.styles[name]
        except KeyError:
            continue
        st.font.name, st.font.size, st.font.bold = FONT, Pt(size), True
        st.font.italic = False
        st.font.color.rgb = BRAND if name != "Heading 3" else RGBColor(0, 0, 0)
        rpr = st.element.get_or_add_rPr()
        rfonts = rpr.find(qn("w:rFonts"))
        if rfonts is None:
            rfonts = OxmlElement("w:rFonts")
            rpr.append(rfonts)
        for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
            rfonts.set(qn(attr), FONT)
        for attr in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
            rfonts.attrib.pop(qn(attr), None)
        st.paragraph_format.space_before = Pt(12 if name == "Heading 1" else 8)
        st.paragraph_format.space_after = Pt(4)
        st.paragraph_format.keep_with_next = True


def _heading(b: DocBuilder, text: str, level: int):
    p = b.doc.add_paragraph(style=f"Heading {level}")
    b.rich(p, text)
    return p


def _page_break(b: DocBuilder) -> None:
    b.doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def form_node_of(node_id: int, nodes: dict[int, TaxonomyNode]) -> TaxonomyNode:
    """Nút "Dạng" của câu: chính nút đó, hoặc nút cha nếu nút là LT/BT."""
    n = nodes[node_id]
    if n.kind and n.parent_id in nodes:
        return nodes[n.parent_id]
    return n


def _answer_label(q: Question) -> str:
    if q.qtype == "TF":
        return " ".join(f"{o.get('label', '')}){'Đ' if o.get('is_true') else 'S'}" for o in q.options or [])
    if q.qtype == "ESSAY":
        return q.answer or "Xem HDG"
    return q.answer or "—"


def build_book_docx(root: TaxonomyNode, path: list[TaxonomyNode], questions: list[Question],
                    nodes: dict[int, TaxonomyNode], order: dict[int, int], with_ids: bool = True,
                    warnings: Optional[list[str]] = None) -> bytes:
    """`order[node_id]` = thứ tự duyệt cây (để sắp các Dạng như trên cây phân loại)."""
    b = DocBuilder(warnings)
    _style_headings(b)
    c = WD_ALIGN_PARAGRAPH.CENTER

    lt = [q for q in questions if q.category == "LT"]
    bt = [q for q in questions if q.category == "BT"]

    # ------------------------------------------------------------ trang bìa
    for _ in range(5):
        b.para("", after=6)
    top = b.para("", align=c, after=6)
    b.run(top, " › ".join(n.name for n in path[:-1]).upper() or "NGÂN HÀNG CÂU HỎI HÓA HỌC", size=13, color="8A94A6")
    b.para("TÀI LIỆU CHUYÊN ĐỀ", bold=True, size=16, align=c, before=24, after=10)
    tp = b.para("", align=c, after=6)
    b.run(tp, root.name.upper(), bold=True, size=24, color="1E3A5F")
    rule = b.para("", align=c, after=24)
    b.run(rule, "─" * 22, color="1E3A5F")
    info = [
        f"Tổng số: {len(questions)} câu hỏi",
        f"A. Lý thuyết: {len(lt)} câu   ·   B. Bài tập: {len(bt)} câu",
        "Mức độ: " + "  ·  ".join(f"{LEVEL_NAMES[k]} {sum(1 for q in questions if q.level == k)}" for k in LEVEL_NAMES),
    ]
    for line in info:
        b.para(line, align=c, size=13, after=4)
    for _ in range(8):
        b.para("", after=6)
    b.para(f"Biên soạn bằng ChemBank Studio · {datetime.now():%d/%m/%Y}", italic=True, size=11, align=c)
    _page_break(b)

    # ------------------------------------------------------------ nội dung
    numbering: dict[int, int] = {}
    counter = 0

    def section(title: str, items: list[Question], form_label: str) -> None:
        nonlocal counter
        _heading(b, title, 1)
        if not items:
            b.para("(Chưa có câu hỏi)", italic=True)
            return
        groups: "OrderedDict[int, list[Question]]" = OrderedDict()
        for q in sorted(items, key=lambda q: (order.get(form_node_of(q.node_id, nodes).id, 0), QTYPE_ORDER.get(q.qtype, 9), q.smart_id)):
            groups.setdefault(form_node_of(q.node_id, nodes).id, []).append(q)
        for k, (form_id, qs) in enumerate(groups.items(), 1):
            _heading(b, f"{form_label} {k}. {nodes[form_id].name}", 2)
            current = None
            for q in qs:
                if q.qtype != current:
                    current = q.qtype
                    _heading(b, QTYPE_HEAD.get(q.qtype, q.qtype), 3)
                counter += 1
                numbering[q.id] = counter
                b.question(q, counter, [])
                if with_ids:
                    p = b.para("", after=4)
                    b.run(p, f"[{q.smart_id} · {LEVEL_NAMES.get(q.level, q.level)}]", size=9, color="8A94A6")

    section("A. CÂU HỎI LÝ THUYẾT", lt, "Chủ đề")
    section("B. CÁC DẠNG BÀI TẬP", bt, "Dạng")

    # ------------------------------------------------------------ đáp án
    _page_break(b)
    _heading(b, "ĐÁP ÁN VÀ HƯỚNG DẪN GIẢI", 1)
    ordered = sorted(questions, key=lambda q: numbering.get(q.id, 0))
    short = [q for q in ordered if q.qtype in ("MCQ", "SHORT")]
    if short:
        _heading(b, "I. Bảng đáp án trắc nghiệm nhiều lựa chọn và trả lời ngắn", 2)
        pairs = 5
        rows = [short[i : i + pairs] for i in range(0, len(short), pairs)]
        tbl = b.doc.add_table(rows=len(rows) + 1, cols=pairs * 2)
        tbl.style = "Table Grid"
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        w = TEXT_W / (pairs * 2)
        for col in range(pairs * 2):
            cell = tbl.rows[0].cells[col]
            _shade(cell)
            p = cell.paragraphs[0]
            _fmt(p, align=WD_ALIGN_PARAGRAPH.CENTER, after=0)
            b.run(p, "Câu" if col % 2 == 0 else "Đáp án", bold=True, size=10)
        for r, chunk in enumerate(rows, 1):
            for k in range(pairs):
                for j, val in enumerate((str(numbering[chunk[k].id]), _answer_label(chunk[k])) if k < len(chunk) else ("", "")):
                    cell = tbl.rows[r].cells[k * 2 + j]
                    cell.width = Cm(w)
                    p = cell.paragraphs[0]
                    _fmt(p, align=WD_ALIGN_PARAGRAPH.CENTER, after=0)
                    b.rich(p, val, bold=j == 0, size=10)
        b.para("", after=4)
    tf = [q for q in ordered if q.qtype == "TF"]
    if tf:
        _heading(b, "II. Đáp án câu đúng sai", 2)
        for q in tf:
            p = b.para("", after=1)
            b.run(p, f"Câu {numbering[q.id]}: ", bold=True)
            b.run(p, _answer_label(q))

    _heading(b, "III. Hướng dẫn giải chi tiết", 2)
    for q in ordered:
        p = b.para("", before=4, keep_next=True, align=WD_ALIGN_PARAGRAPH.JUSTIFY)
        b.run(p, f"Câu {numbering[q.id]}. ", bold=True)
        if q.qtype != "ESSAY":
            b.run(p, "Đáp án: ", italic=True)
            b.rich(p, _answer_label(q), bold=True)
        if q.solution and q.solution.strip():
            sp = b.para("", align=WD_ALIGN_PARAGRAPH.JUSTIFY, after=2)
            b.rich_lines(sp, q.solution)
        else:
            b.para("(Chưa có lời giải chi tiết)", italic=True, size=11)

    b.footer(root.name)
    return b.save()
