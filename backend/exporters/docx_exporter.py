"""Xuất đề thi ra Word (.docx): khổ A4, Times New Roman 12pt, công thức Equation gốc (OMML).

- `build_exam_docx`  : một mã đề (hoặc đề gốc) theo `layout` của shuffle_service.
- `build_answer_docx`: bảng đáp án đối chiếu các mã đề + bảng vị trí câu + hướng dẫn giải chi tiết.
- `build_zip`        : gói tất cả thành một file .zip.
"""
from __future__ import annotations

import io
import re
import unicodedata
import zipfile
from typing import Optional

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from backend.config import IMAGES_DIR
from backend.exporters.omml import latex_to_omml, math_para, plain_length, segments
from backend.models import Question

FONT = "Times New Roman"
PAGE_W, MARGIN_L, MARGIN_R = 21.0, 2.0, 1.5
TEXT_W = PAGE_W - MARGIN_L - MARGIN_R  # 17.5 cm
OPT_INDENT = 0.5
MCQ_LABELS = "ABCDEFGH"
TF_LABELS = "abcdefgh"
PART_TITLES = {
    1: ("PHẦN I. Câu trắc nghiệm nhiều phương án lựa chọn.",
        "Thí sinh trả lời từ câu 1 đến câu {n}. Mỗi câu hỏi thí sinh chỉ chọn một phương án."),
    2: ("PHẦN II. Câu trắc nghiệm đúng sai.",
        "Thí sinh trả lời từ câu 1 đến câu {n}. Trong mỗi ý a), b), c), d) ở mỗi câu, thí sinh chọn đúng hoặc sai."),
    3: ("PHẦN III. Câu trắc nghiệm trả lời ngắn.", "Thí sinh trả lời từ câu 1 đến câu {n}."),
    4: ("PHẦN IV. Tự luận.", "Thí sinh trình bày lời giải từ câu 1 đến câu {n}."),
}
ROMAN = {1: "I", 2: "II", 3: "III", 4: "IV"}
IMG_MAX_W, IMG_MAX_H = 12.0, 8.0  # cm — ảnh trong đề
_IMG_LINE = re.compile(r"(!\[[^\]]*\]\([A-Za-z0-9_.\-]+\)\s*)+")


def slugify(s: str) -> str:
    s = unicodedata.normalize("NFD", s or "")
    s = "".join(c for c in s if unicodedata.category(c) != "Mn").replace("đ", "d").replace("Đ", "D")
    return re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_")[:60] or "De_thi"


# ====================================================================== tiện ích docx
def _set_cell_border(cell, sz: int = 8) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    borders = OxmlElement("w:tcBorders")
    for edge in ("top", "left", "bottom", "right"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), str(sz))
        el.set(qn("w:color"), "000000")
        borders.append(el)
    tc_pr.append(borders)


def _shade(cell, fill: str = "E7ECF3") -> None:
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    cell._tc.get_or_add_tcPr().append(shd)


def _add_field(paragraph, instr: str, size: Optional[float] = None, italic: bool = False) -> None:
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), instr)
    run = OxmlElement("w:r")
    if size or italic:
        rpr = OxmlElement("w:rPr")
        if italic:
            rpr.append(OxmlElement("w:i"))
        if size:
            sz = OxmlElement("w:sz")
            sz.set(qn("w:val"), str(int(size * 2)))
            rpr.append(sz)
        run.append(rpr)
    t = OxmlElement("w:t")
    t.text = "1"
    run.append(t)
    fld.append(run)
    paragraph._p.append(fld)


def _fmt(p, *, align=None, before: float = 0, after: float = 2, indent: float = 0, keep_next: bool = False):
    pf = p.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    if indent:
        pf.left_indent = Cm(indent)
    if align is not None:
        p.alignment = align
    if keep_next:
        pf.keep_with_next = True
    return p


# ====================================================================== bộ dựng tài liệu
class DocBuilder:
    def __init__(self, warnings: Optional[list[str]] = None):
        self.doc = Document()
        self.warnings = warnings if warnings is not None else []
        self._setup()

    def _setup(self) -> None:
        sec = self.doc.sections[0]
        sec.orientation = WD_ORIENT.PORTRAIT
        sec.page_width, sec.page_height = Cm(PAGE_W), Cm(29.7)
        sec.left_margin, sec.right_margin = Cm(MARGIN_L), Cm(MARGIN_R)
        sec.top_margin, sec.bottom_margin = Cm(1.5), Cm(1.5)
        sec.header_distance, sec.footer_distance = Cm(0.8), Cm(0.8)
        normal = self.doc.styles["Normal"]
        normal.font.name = FONT
        normal.font.size = Pt(12)
        rpr = normal.element.get_or_add_rPr()
        rfonts = rpr.find(qn("w:rFonts"))
        if rfonts is None:
            rfonts = OxmlElement("w:rFonts")
            rpr.append(rfonts)
        for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
            rfonts.set(qn(attr), FONT)
        normal.paragraph_format.space_after = Pt(2)
        normal.paragraph_format.line_spacing = 1.1
        try:  # số trang (trường PAGE/NUMPAGES) cùng cỡ chữ với chân trang
            self.doc.styles["Footer"].font.size = Pt(10)
        except KeyError:
            pass
        for name in ("Table Grid",):
            try:
                self.doc.styles[name].font.name = FONT
            except KeyError:
                pass

    # ------------------------------------------------------------------ văn bản giàu
    def para(self, text: str = "", *, bold=False, italic=False, size: Optional[float] = None, align=None,
             before: float = 0, after: float = 2, indent: float = 0, keep_next: bool = False, container=None):
        p = (container or self.doc).add_paragraph()
        _fmt(p, align=align, before=before, after=after, indent=indent, keep_next=keep_next)
        if text:
            self.rich(p, text, bold=bold, italic=italic, size=size)
        return p

    def run(self, p, text: str, *, bold=False, italic=False, size: Optional[float] = None, color: Optional[str] = None):
        r = p.add_run(text)
        r.bold = bold or None
        r.italic = italic or None
        if size:
            r.font.size = Pt(size)
        if color:
            r.font.color.rgb = RGBColor.from_string(color)
        return r

    def _text(self, p, text: str, bold, italic, size):
        lines = text.split("\n")
        for i, line in enumerate(lines):
            if i:
                p.add_run().add_break()
            if line:
                self.run(p, line, bold=bold, italic=italic, size=size)

    def _math(self, p, tex: str, display: bool, size):
        try:
            omath = latex_to_omml(tex)
        except ValueError as e:
            self.warnings.append(str(e))
            self.run(p, tex, italic=True, size=size)
            return
        if display:
            # công thức riêng dòng: xuống dòng trước/sau trong cùng đoạn
            if p.runs or len(p._p) > 1:
                p.add_run().add_break()
            p._p.append(math_para(omath))
        else:
            p._p.append(omath)

    def _image(self, p, name: str, max_w: float, max_h: float = IMG_MAX_H):
        path = IMAGES_DIR / name
        if not path.exists():
            self.warnings.append(f"Thiếu file ảnh {name}")
            self.run(p, f"[thiếu ảnh {name}]", italic=True)
            return
        data = path.read_bytes()
        width_cm, height_cm = max_w, None
        try:
            from PIL import Image

            with Image.open(io.BytesIO(data)) as im:
                dpi = im.info.get("dpi", (96, 96))[0] or 96
                dpi = dpi if 50 <= dpi <= 600 else 96
                w_cm, h_cm = im.size[0] / dpi * 2.54, im.size[1] / dpi * 2.54
                scale = min(1.0, max_w / w_cm, max_h / h_cm)
                width_cm, height_cm = w_cm * scale, h_cm * scale
                if path.suffix.lower() not in (".png", ".jpg", ".jpeg", ".gif", ".bmp"):
                    buf = io.BytesIO()
                    im.convert("RGBA" if "A" in im.mode else "RGB").save(buf, "PNG")
                    data = buf.getvalue()
        except Exception:  # noqa: BLE001 - để python-docx tự xử lý
            pass
        try:
            kw = {"width": Cm(width_cm)} if height_cm is None else {"width": Cm(width_cm), "height": Cm(height_cm)}
            p.add_run().add_picture(io.BytesIO(data), **kw)
        except Exception as e:  # noqa: BLE001
            self.warnings.append(f"Không chèn được ảnh {name}: {e}")
            self.run(p, f"[ảnh {name}]", italic=True)

    def rich_lines(self, p, text: str, *, container=None, **kw) -> None:
        """Như `rich` nhưng mỗi dòng (\\n) là một đoạn riêng cùng định dạng với `p`.

        Tránh ngắt dòng thủ công trong đoạn căn đều (Word giãn chữ ở dòng trước dấu ngắt).
        """
        lines = (text or "").split("\n")
        self.rich(p, lines[0], **kw)
        pf = p.paragraph_format
        for line in lines[1:]:
            np_ = (container or self.doc).add_paragraph()
            only_img = bool(_IMG_LINE.fullmatch(line.strip()))
            _fmt(np_, align=WD_ALIGN_PARAGRAPH.CENTER if only_img else p.alignment, after=2,
                 keep_next=bool(pf.keep_with_next))
            if pf.left_indent:
                np_.paragraph_format.left_indent = pf.left_indent
            self.rich(np_, line, **kw)
            p = np_

    def rich(self, p, text: str, *, bold=False, italic=False, size: Optional[float] = None, max_img_w: float = IMG_MAX_W):
        for s in segments(text or ""):
            if s.kind == "text":
                self._text(p, s.value, bold, italic, size)
            elif s.kind == "math":
                self._math(p, s.value, s.display, size)
            else:
                self._image(p, s.value, max_img_w)

    # ------------------------------------------------------------------ khối đề thi
    def header(self, settings: dict, code_label: str, title: str) -> None:
        tbl = self.doc.add_table(rows=1, cols=2)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        tbl.autofit = False
        left, right = tbl.rows[0].cells
        left.width, right.width = Cm(7.0), Cm(10.5)
        c = WD_ALIGN_PARAGRAPH.CENTER
        lp = left.paragraphs[0]
        _fmt(lp, align=c, after=0)
        self.run(lp, (settings.get("so_gd") or "").upper())
        self.para((settings.get("truong") or "").upper(), bold=True, align=c, after=0, container=left)
        line = self.para("", align=c, after=2, container=left)
        self.run(line, "────────")
        pg = self.para("", align=c, after=0, container=left)
        self.run(pg, "(Đề thi có ", italic=True)
        _add_field(pg, "NUMPAGES", italic=True)
        self.run(pg, " trang)", italic=True)

        rp = right.paragraphs[0]
        _fmt(rp, align=c, after=0)
        self.run(rp, (settings.get("ky_thi") or title).upper(), bold=True)
        if settings.get("nam_hoc"):
            self.para(f"NĂM HỌC {settings['nam_hoc']}".upper(), bold=True, align=c, after=0, container=right)
        self.para(f"Môn: {settings.get('mon') or 'HÓA HỌC'}", bold=True, align=c, after=0, container=right)
        if settings.get("thoi_gian"):
            self.para(f"Thời gian làm bài: {settings['thoi_gian']}", italic=True, align=c, after=0, container=right)

        self.para("", after=2)
        info = self.doc.add_table(rows=1, cols=2)
        info.autofit = False
        a, b = info.rows[0].cells
        a.width, b.width = Cm(13.5), Cm(4.0)
        ap = a.paragraphs[0]
        _fmt(ap, after=2)
        self.run(ap, "Họ, tên thí sinh: ")
        self.run(ap, "." * 62)
        bp = self.para("", after=0, container=a)
        self.run(bp, "Số báo danh: ")
        self.run(bp, "." * 68)
        _set_cell_border(b, 10)
        mp = b.paragraphs[0]
        _fmt(mp, align=c, before=4, after=4)
        self.run(mp, code_label, bold=True, size=13)

    def atomic_masses(self, settings: dict) -> None:
        if not settings.get("show_atomic_masses") or not (settings.get("atomic_masses") or "").strip():
            return
        text = settings["atomic_masses"].strip()
        p = self.para("", before=6, after=4, align=WD_ALIGN_PARAGRAPH.JUSTIFY)
        if not re.match(r"(?i)^cho biết", text):
            self.run(p, "Cho biết nguyên tử khối: ", bold=True, italic=True)
        self.rich(p, text, italic=True)

    def footer(self, label: str) -> None:
        fp = self.doc.sections[0].footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        self.run(fp, "Trang ", size=10)
        _add_field(fp, "PAGE", size=10)
        self.run(fp, "/", size=10)
        _add_field(fp, "NUMPAGES", size=10)
        if label:
            self.run(fp, f" – {label}", size=10)

    def part_heading(self, part: int, count: int) -> None:
        head, note = PART_TITLES[part]
        p = self.para("", before=8, after=3, keep_next=True, align=WD_ALIGN_PARAGRAPH.JUSTIFY)
        self.run(p, head + " ", bold=True)
        self.run(p, note.format(n=count))

    # ------------------------------------------------------------------ câu hỏi
    def question(self, q: Question, number: int, order: list[str]) -> None:
        p = self.para("", before=3, keep_next=q.qtype in ("MCQ", "TF"), align=WD_ALIGN_PARAGRAPH.JUSTIFY)
        self.run(p, f"Câu {number}. ", bold=True)
        self.rich_lines(p, q.content)
        opts = {str(o.get("label")): o for o in q.options or []}
        if q.qtype == "MCQ":
            ordered = [opts[l] for l in order if l in opts] or list(opts.values())
            self.mcq_options([o.get("content", "") for o in ordered])
        elif q.qtype == "TF":
            ordered = [opts[l] for l in order if l in opts] or list(opts.values())
            for i, o in enumerate(ordered):
                op = self.para("", indent=OPT_INDENT, keep_next=i < len(ordered) - 1, align=WD_ALIGN_PARAGRAPH.JUSTIFY)
                self.run(op, f"{TF_LABELS[i]}) ", bold=True)
                self.rich(op, o.get("content", ""))

    def mcq_options(self, contents: list[str]) -> None:
        """Tự chọn 4 cột / 2 cột / 1 cột theo độ dài thực tế của phương án."""
        n = len(contents)
        lengths = [plain_length(c) + 3 for c in contents]
        has_img = any("![" in c for c in contents)
        longest = max(lengths) if lengths else 0
        if has_img:
            cols = 2 if n > 1 else 1
        elif longest <= 19:
            cols = min(4, n) or 1
        elif longest <= 40:
            cols = 2
        else:
            cols = 1
        col_w = (TEXT_W - OPT_INDENT) / max(cols, 1)
        max_img = col_w - 0.8
        rows = [contents[i : i + cols] for i in range(0, n, cols)]
        for r_idx, row in enumerate(rows):
            p = self.para("", keep_next=r_idx < len(rows) - 1)
            if cols == 1:
                p.paragraph_format.left_indent = Cm(OPT_INDENT + 0.6)
                p.paragraph_format.first_line_indent = Cm(-0.6)
            else:
                for k in range(cols):
                    p.paragraph_format.tab_stops.add_tab_stop(Cm(OPT_INDENT + k * col_w))
            for k, content in enumerate(row):
                idx = r_idx * cols + k
                if cols > 1:
                    self.run(p, "\t")
                self.run(p, f"{MCQ_LABELS[idx]}. ", bold=True)
                self.rich(p, content, max_img_w=max_img)

    def end_mark(self) -> None:
        self.para("------------- HẾT -------------", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, before=12, after=2)
        self.para("- Thí sinh không được sử dụng tài liệu;", italic=True, size=11, after=0)
        self.para("- Cán bộ coi thi không giải thích gì thêm.", italic=True, size=11, after=0)

    def save(self) -> bytes:
        buf = io.BytesIO()
        self.doc.save(buf)
        return buf.getvalue()


# ====================================================================== tài liệu hoàn chỉnh
def _parts(layout: list[dict]) -> dict[int, list[dict]]:
    out: dict[int, list[dict]] = {}
    for it in layout:
        out.setdefault(it["part"], []).append(it)
    return out


def build_exam_docx(title: str, settings: dict, layout: list[dict], qmap: dict[int, Question],
                    code: Optional[str], warnings: Optional[list[str]] = None) -> bytes:
    b = DocBuilder(warnings)
    label = f"Mã đề thi {code}" if code else "ĐỀ GỐC"
    b.header(settings, label, title)
    b.atomic_masses(settings)
    for part, items in sorted(_parts(layout).items()):
        b.part_heading(part, len(items))
        for it in items:
            q = qmap.get(it["question_id"])
            if q is not None:
                b.question(q, it["number"], it.get("order") or [])
    b.end_mark()
    b.footer(f"Mã đề {code}" if code else "Đề gốc")
    return b.save()


def _tf_text(answer: str) -> str:
    return " ".join(f"{TF_LABELS[i]}){c}" for i, c in enumerate(answer))


def _grid(b: DocBuilder, header: list[str], rows: list[list[str]], first_w: float = 2.2) -> None:
    tbl = b.doc.add_table(rows=1 + len(rows), cols=len(header))
    tbl.style = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    other_w = (TEXT_W - first_w) / max(len(header) - 1, 1)
    for r_idx, values in enumerate([header] + rows):
        for c_idx, val in enumerate(values):
            cell = tbl.rows[r_idx].cells[c_idx]
            cell.width = Cm(first_w if c_idx == 0 else other_w)
            p = cell.paragraphs[0]
            _fmt(p, align=WD_ALIGN_PARAGRAPH.CENTER, after=0)
            if r_idx == 0:
                _shade(cell)
            b.rich(p, val, bold=r_idx == 0 or c_idx == 0, size=11)
    b.para("", after=4)


def build_answer_docx(title: str, settings: dict, original: list[dict], variants: dict[str, list[dict]],
                      qmap: dict[int, Question], warnings: Optional[list[str]] = None) -> bytes:
    b = DocBuilder(warnings)
    c = WD_ALIGN_PARAGRAPH.CENTER
    if settings.get("truong"):
        b.para(settings["truong"].upper(), bold=True, align=c, after=0)
    b.para("ĐÁP ÁN VÀ HƯỚNG DẪN GIẢI", bold=True, size=14, align=c, before=4, after=0)
    b.para(title, italic=True, align=c, after=8)

    codes = list(variants) or []
    sources = {code: variants[code] for code in codes} if codes else {"Gốc": original}
    keys = list(sources)
    chunks = [keys[i : i + 8] for i in range(0, len(keys), 8)]

    # ---------------- 1. Bảng đáp án đối chiếu các mã đề
    b.para("I. BẢNG ĐÁP ÁN", bold=True, before=4, after=4)
    orig_parts = _parts(original)
    for part in sorted(orig_parts):
        if part == 4:
            continue
        count = len(orig_parts[part])
        note = {1: "mỗi câu 0,25 điểm", 2: "đúng 1 ý 0,1đ; 2 ý 0,25đ; 3 ý 0,5đ; 4 ý 1,0đ", 3: "mỗi câu 0,25 điểm"}
        b.para(f"Phần {ROMAN[part]} ({note.get(part, '')})", bold=True, italic=True, before=4, after=2, keep_next=True)
        for chunk in chunks:
            header = ["Câu"] + [f"Mã {k}" if k != "Gốc" else "Đề gốc" for k in chunk]
            rows = []
            for n in range(1, count + 1):
                row = [str(n)]
                for k in chunk:
                    it = next((x for x in sources[k] if x["part"] == part and x["number"] == n), None)
                    ans = (it or {}).get("answer", "")
                    row.append(_tf_text(ans) if part == 2 and ans else ans)
                rows.append(row)
            _grid(b, header, rows, first_w=1.4)

    # ---------------- 2. Vị trí câu gốc trong từng mã đề
    if codes:
        b.para("II. BẢNG ĐỐI CHIẾU VỊ TRÍ CÂU HỎI", bold=True, before=8, after=2)
        b.para("Mỗi ô ghi số thứ tự của câu (đề gốc) trong mã đề tương ứng.", italic=True, size=11, after=4)
        for chunk in chunks:
            header = ["Câu gốc"] + [f"Mã {k}" for k in chunk]
            rows = []
            for it in original:
                row = [f"{ROMAN[it['part']]}.{it['number']}"]
                for k in chunk:
                    pos = next((x for x in sources[k] if x["question_id"] == it["question_id"]), None)
                    row.append(str(pos["number"]) if pos else "")
                rows.append(row)
            _grid(b, header, rows, first_w=2.0)

    # ---------------- 3. Hướng dẫn giải chi tiết (theo đề gốc)
    b.para(("III" if codes else "II") + ". HƯỚNG DẪN GIẢI CHI TIẾT (THEO THỨ TỰ ĐỀ GỐC)", bold=True, before=8, after=4,
           keep_next=True)
    for part, items in sorted(orig_parts.items()):
        b.para(PART_TITLES[part][0], bold=True, before=6, after=2, keep_next=True)
        for it in items:
            q = qmap.get(it["question_id"])
            if q is None:
                continue
            p = b.para("", before=4, keep_next=True, align=WD_ALIGN_PARAGRAPH.JUSTIFY)
            b.run(p, f"Câu {it['number']}. ", bold=True)
            b.run(p, f"[{q.smart_id}] ", size=9, color="64748B")
            b.rich_lines(p, q.content)
            if q.qtype == "MCQ":
                b.mcq_options([o.get("content", "") for o in q.options or []])
            elif q.qtype == "TF":
                for i, o in enumerate(q.options or []):
                    op = b.para("", indent=OPT_INDENT)
                    b.run(op, f"{TF_LABELS[i]}) ", bold=True)
                    b.rich(op, o.get("content", ""))
                    b.run(op, "  → Đúng" if o.get("is_true") else "  → Sai", bold=True, color="1D4ED8")
            if q.qtype != "TF" and q.qtype != "ESSAY" and it.get("answer"):
                ap = b.para("", before=2)
                b.run(ap, "Đáp án: ", bold=True, color="1D4ED8")
                b.rich(ap, it["answer"], bold=True)
            if (q.solution or "").strip():
                sp = b.para("", before=2, align=WD_ALIGN_PARAGRAPH.JUSTIFY)
                b.run(sp, "Hướng dẫn chấm: " if q.qtype == "ESSAY" else "Lời giải: ", bold=True, italic=True)
                b.rich_lines(sp, q.solution)
    b.footer("Đáp án & HDG")
    return b.save()


def build_zip(title: str, settings: dict, original: list[dict], variants: dict[str, list[dict]],
              qmap: dict[int, Question]) -> bytes:
    slug = slugify(title)
    warnings: list[str] = []
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(f"{slug}_De_goc.docx", build_exam_docx(title, settings, original, qmap, None, warnings))
        for code, layout in variants.items():
            z.writestr(f"{slug}_Ma_de_{code}.docx", build_exam_docx(title, settings, layout, qmap, code, warnings))
        z.writestr(f"{slug}_Dap_an_va_HDG.docx", build_answer_docx(title, settings, original, variants, qmap, warnings))
        uniq = list(dict.fromkeys(warnings))
        if uniq:
            z.writestr("CANH_BAO.txt", "Một số nội dung chưa chuyển được (đã giữ dạng chữ):\n\n" + "\n".join(uniq))
    return buf.getvalue()
