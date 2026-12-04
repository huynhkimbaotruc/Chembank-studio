"""Đọc file Word (.docx) thành danh sách câu hỏi.

Quy tắc nhận diện:
- Câu mới: dòng bắt đầu bằng "Câu 1." / "Câu 2:" / "Bài 3." ... hoặc thẻ "[ID: ...]".
- "PHẦN I/II/III/IV" (hoặc tiêu đề chứa "đúng sai", "trả lời ngắn", "tự luận") gợi ý dạng thức.
- Phương án "A. B. C. D." (có thể nhiều phương án trên 1 dòng, cách nhau bởi tab/khoảng trắng,
  hoặc nằm trong bảng); mệnh đề Đúng/Sai "a) b) c) d)".
- Đáp án: dòng "Đáp án: ..." hoặc định dạng in đậm / gạch chân / chữ đỏ / tô sáng trên phương án.
- Lời giải: các dòng sau "Lời giải:" / "Hướng dẫn giải:" / "Hướng dẫn chấm:" (hoặc sau dòng "Đáp án").
- Thẻ metadata: [Mức độ: ...] [Loại: ...] [Dạng: ...] [Dạng thức: ...] [Mã nhánh: ...] [ID: ...] [Nguồn: ...].
- Ảnh nhúng được nén, lưu vào data/images (tên tạm) và chèn đúng vị trí bằng `![](tên_file)`.
- Công thức gõ dạng LaTeX $...$ / $$...$$ được giữ nguyên. Equation (OMML) của Word chưa hỗ trợ -> cảnh báo.
"""
from __future__ import annotations

import io
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from docx import Document
from docx.text.run import Run

from backend.parsers.common import ParsedQuestion, _fold, extract_tags, finalize, norm_qtype
from backend.services import image_service

NS = {
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "v": "urn:schemas-microsoft-com:vml",
    "m": "http://schemas.openxmlformats.org/officeDocument/2006/math",
}
W = "{%s}" % NS["w"]
W_P, W_TBL, W_R, W_T, W_TAB, W_BR, W_CR = (W + x for x in ("p", "tbl", "r", "t", "tab", "br", "cr"))
A_BLIP = "{%s}blip" % NS["a"]
V_IMAGEDATA = "{%s}imagedata" % NS["v"]
R_EMBED = "{%s}embed" % NS["r"]
R_ID = "{%s}id" % NS["r"]
M_OMATH = "{%s}oMath" % NS["m"]

Q_START_RE = re.compile(r"^\s*(?:Câu|Cau|Bài|Bai|Question)\s*(\d+)\s*[.:)]?\s*", re.I)
ID_START_RE = re.compile(r"^\s*\[\s*ID\s*:", re.I)
SECTION_RE = re.compile(r"^\s*PH[ẦẦA]N\s+(IV|III|II|I|[1-4])\b(.*)$", re.I)
MCQ_START_RE = re.compile(r"^\s*([A-D])\s*[.)]\s*")
MCQ_ANY_RE = re.compile(r"(?:^|(?<=\s))([A-D])\s*[.)]\s+")
TF_START_RE = re.compile(r"^\s*([a-d])\s*[.)]\s*")
ANSWER_RE = re.compile(r"^\s*(?:Đáp\s*án|Dap\s*an|ĐA|Đáp\s*số|Dap\s*so|Answer|Key)\s*[:.]\s*(.*)$", re.I)
SOLUTION_RE = re.compile(
    r"^\s*(?:(?:Lời\s*giải|Loi\s*giai|Hướng\s*dẫn\s*giải|Hướng\s*dẫn\s*chấm|HDG)(?:\s*chi\s*tiết)?\s*[:.]?|Giải\s*:)\s*(.*)$",
    re.I,
)
SECTION_QTYPE = {"I": "MCQ", "1": "MCQ", "II": "TF", "2": "TF", "III": "SHORT", "3": "SHORT", "IV": "ESSAY", "4": "ESSAY"}


@dataclass
class Line:
    text: str
    marks: list[Optional[bool]]  # True = in đậm/gạch chân/đỏ; None = ký tự trung tính (ảnh)


@dataclass
class _Opt:
    label: str
    text: str
    label_marked: bool
    content_marked: bool


@dataclass
class _Builder:
    index: int
    hint: Optional[str]
    stem: list[str] = field(default_factory=list)
    mcq: list[_Opt] = field(default_factory=list)
    tf: list[_Opt] = field(default_factory=list)
    tf_raw: list[str] = field(default_factory=list)
    answer_raw: str = ""
    solution: list[str] = field(default_factory=list)
    state: str = "stem"


class DocxParseContext:
    def __init__(self, doc):
        self.doc = doc
        self.omml = False
        self.image_warnings: list[str] = []
        self.images_saved: list[str] = []


# ---------------------------------------------------------------- đọc run / đoạn văn
def _run_marked(r_el, paragraph) -> bool:
    try:
        run = Run(r_el, paragraph)
        if run.bold:
            return True
        if run.underline not in (None, False):
            return True
        font = run.font
        if font.highlight_color is not None:
            return True
        if font.color is not None and font.color.type is not None and font.color.rgb is not None:
            rgb = font.color.rgb
            r, g, b = rgb[0], rgb[1], rgb[2]
            if r >= 0xB0 and g <= 0x70 and b <= 0x70:
                return True
    except Exception:
        return False
    return False


def _image_from_rel(ctx: DocxParseContext, rid: str) -> Optional[str]:
    try:
        part = ctx.doc.part.related_parts[rid]
    except KeyError:
        return None
    ext = Path(str(part.partname)).suffix.lower() or ".png"
    name, warning = image_service.save_temp_image(part.blob, ext)
    ctx.images_saved.append(name)
    if warning:
        ctx.image_warnings.append(warning)
    return name


def _paragraph_lines(p_el, ctx: DocxParseContext) -> list[Line]:
    if next(p_el.iter(M_OMATH), None) is not None:
        ctx.omml = True
    chars: list[str] = []
    marks: list[Optional[bool]] = []

    def push(text: str, mark: Optional[bool]):
        chars.extend(text)
        marks.extend([mark] * len(text))

    for r_el in p_el.iter(W_R):
        marked = _run_marked(r_el, None)
        for child in r_el:
            tag = child.tag
            if tag == W_T:
                push((child.text or "").replace("\xa0", " "), marked)
            elif tag == W_TAB:
                push("\t", False)
            elif tag in (W_BR, W_CR):
                push("\n", False)
            else:
                rids = [b.get(R_EMBED) for b in child.iter(A_BLIP)] + [v.get(R_ID) for v in child.iter(V_IMAGEDATA)]
                for rid in filter(None, rids):
                    name = _image_from_rel(ctx, rid)
                    if name:
                        push(f" ![]({name}) ", None)

    text = "".join(chars)
    lines: list[Line] = []
    start = 0
    for i, ch in enumerate(text + "\n"):
        if ch == "\n":
            lines.append(Line(text[start:i], marks[start:i]))
            start = i + 1
    return lines


def _iter_lines(ctx: DocxParseContext):
    body = ctx.doc.element.body
    for el in body.iterchildren():
        if el.tag == W_P:
            yield from _paragraph_lines(el, ctx)
        elif el.tag == W_TBL:
            for p in el.iter(W_P):
                yield from _paragraph_lines(p, ctx)


# ---------------------------------------------------------------- tách phương án
def _segment_marked(marks: list[Optional[bool]], text: str) -> bool:
    vals = [m for m, c in zip(marks, text) if m is not None and not c.isspace()]
    return bool(vals) and sum(vals) / len(vals) > 0.5


def _split_options(line: Line, pattern: re.Pattern, labels: str) -> list[_Opt]:
    accepted = []
    expected = None
    for m in pattern.finditer(line.text):
        lab = m.group(1)
        if expected is None:
            if lab not in labels:
                continue
        elif lab != expected:
            continue
        accepted.append(m)
        idx = labels.index(lab)
        expected = labels[idx + 1] if idx + 1 < len(labels) else "#"
    out = []
    for i, m in enumerate(accepted):
        end = accepted[i + 1].start() if i + 1 < len(accepted) else len(line.text)
        seg_text = line.text[m.end():end]
        seg_marks = line.marks[m.end():end]
        out.append(
            _Opt(
                label=m.group(1),
                text=seg_text.replace("\t", " ").strip(),
                label_marked=bool(line.marks[m.start(1)]) if m.start(1) < len(line.marks) else False,
                content_marked=_segment_marked(seg_marks, seg_text),
            )
        )
    return out


def _unique(flags: list[bool]) -> Optional[int]:
    idx = [i for i, f in enumerate(flags) if f]
    return idx[0] if len(idx) == 1 else None


# ---------------------------------------------------------------- dựng câu hỏi
def _tf_from_answer(raw: str) -> dict[str, bool]:
    f = _fold(raw)
    compact = re.sub(r"[^ds]", "", f)
    pairs = re.findall(r"\b([a-d])\s*[).:\-–]?\s*(dung|sai|d|s)\b", f)
    if pairs:
        return {lab: val in ("dung", "d") for lab, val in pairs}
    if len(compact) == 4 and re.fullmatch(r"[ds ,;.\-]+", f.strip()):
        return {lab: c == "d" for lab, c in zip("abcd", compact)}
    return {}


def _build(b: _Builder) -> ParsedQuestion:
    q = ParsedQuestion(index=b.index, qtype="")
    stem = extract_tags("\n".join(b.stem), q)
    tag_qtype = q.qtype or None
    hint = tag_qtype or b.hint
    solution = extract_tags("\n".join(b.solution), q)

    tf_ans = _tf_from_answer(b.answer_raw) if b.answer_raw else {}
    tf_has_truth = bool(tf_ans) or any(o.content_marked for o in b.tf)

    if b.mcq and hint != "ESSAY":
        qtype = "MCQ"
    elif b.tf and (hint == "TF" or (hint is None and len(b.tf) == 4 and tf_has_truth)):
        qtype = "TF"
    else:
        if b.tf:  # mệnh đề a) b) ... thực ra là ý nhỏ của bài tự luận
            stem = "\n".join([stem, *b.tf_raw]) if stem else "\n".join(b.tf_raw)
        if hint in ("SHORT", "ESSAY"):
            qtype = hint
        elif hint == "MCQ":
            qtype = "MCQ"
        else:
            ans = b.answer_raw.strip()
            qtype = "SHORT" if ans and len(ans) <= 6 and re.fullmatch(r"[-+]?[\d.,]+", ans) else "ESSAY"
    q.qtype = qtype
    q.content = stem
    q.solution = solution

    if qtype == "MCQ":
        q.options = [{"label": o.label, "content": o.text} for o in b.mcq]
        m = re.search(r"\b([A-D])\b", b.answer_raw.upper()) if b.answer_raw else None
        if m:
            q.answer = m.group(1)
        else:
            pick = _unique([o.content_marked for o in b.mcq])
            if pick is None:
                pick = _unique([o.label_marked for o in b.mcq])
            if pick is not None:
                q.answer = b.mcq[pick].label
                q.warnings.append(f"Đáp án {q.answer} nhận diện qua định dạng (đậm/gạch chân/màu) — hãy kiểm tra lại.")
            elif any(o.content_marked or o.label_marked for o in b.mcq):
                q.warnings.append("Nhiều phương án cùng được định dạng nổi bật — không xác định được đáp án.")
    elif qtype == "TF":
        opts = []
        for o in b.tf:
            truth = tf_ans.get(o.label) if tf_ans else (True if o.content_marked else (False if tf_has_truth else None))
            opts.append({"label": o.label, "content": o.text, "is_true": truth})
        q.options = opts
    else:
        q.answer = b.answer_raw.strip().rstrip(".")
    return finalize(q)


def parse_docx(data: bytes) -> tuple[list[ParsedQuestion], list[str]]:
    """Trả về (danh sách câu hỏi, cảnh báo chung)."""
    doc = Document(io.BytesIO(data))
    ctx = DocxParseContext(doc)
    builders: list[_Builder] = []
    cur: Optional[_Builder] = None
    section_hint: Optional[str] = None
    running = 0

    for line in _iter_lines(ctx):
        text = line.text
        if not text.strip():
            continue

        sec = SECTION_RE.match(text)
        if sec:
            numeral = sec.group(1).upper()
            rest = _fold(sec.group(2))
            section_hint = (
                "TF" if "dung sai" in rest else
                "SHORT" if "tra loi ngan" in rest else
                "ESSAY" if "tu luan" in rest else
                "MCQ" if ("nhieu" in rest and ("lua chon" in rest or "phuong an" in rest)) else
                SECTION_QTYPE.get(numeral)
            )
            cur = None
            continue

        qm = Q_START_RE.match(text)
        starts_with_id = bool(ID_START_RE.match(text))
        if qm or (starts_with_id and (cur is None or cur.stem or cur.mcq or cur.tf)):
            running += 1
            idx = int(qm.group(1)) if qm else running
            cur = _Builder(index=idx, hint=section_hint)
            builders.append(cur)
            if qm:
                line = Line(text[qm.end():], line.marks[qm.end():])
                text = line.text
                if not text.strip():
                    continue
        if cur is None:
            continue  # tiêu đề / hướng dẫn trước câu đầu tiên

        am = ANSWER_RE.match(text)
        if am:
            cur.answer_raw = am.group(1).strip()
            cur.state = "answer"
            continue
        sm = SOLUTION_RE.match(text)
        if sm:
            cur.state = "solution"
            if sm.group(1).strip():
                cur.solution.append(sm.group(1).strip())
            continue

        if cur.state in ("stem", "opts"):
            if MCQ_START_RE.match(text) and not cur.tf:
                opts = _split_options(line, MCQ_ANY_RE, "ABCD")
                if opts:
                    cur.mcq.extend(opts)
                    cur.state = "opts"
                    continue
            tm = TF_START_RE.match(text)
            if tm and not cur.mcq:
                seg = Line(text[tm.end():], line.marks[tm.end():])
                cur.tf.append(_Opt(tm.group(1), seg.text.replace("\t", " ").strip(), False, _segment_marked(seg.marks, seg.text)))
                cur.tf_raw.append(text.strip())
                cur.state = "opts"
                continue
            if cur.state == "opts":
                target = cur.mcq[-1] if cur.mcq else cur.tf[-1]
                target.text = f"{target.text}\n{text.strip()}"
                if cur.tf and not cur.mcq:
                    cur.tf_raw[-1] += "\n" + text.strip()
                continue
            cur.stem.append(text.replace("\t", " ").rstrip())
        else:
            # Sau "Đáp án:" mà không có tiêu đề lời giải -> coi là lời giải
            cur.solution.append(text.replace("\t", " ").rstrip())

    questions = [_build(b) for b in builders]
    general: list[str] = []
    if ctx.omml:
        general.append("File có công thức dạng Equation của Word (OMML) — chưa được hỗ trợ, phần đó sẽ bị bỏ qua. Hãy gõ công thức dạng LaTeX $...$.")
    general += sorted(set(ctx.image_warnings))
    if not questions:
        general.append("Không tìm thấy câu hỏi nào. Mỗi câu cần bắt đầu bằng 'Câu 1.', 'Câu 2.'... hoặc thẻ [ID: ...].")
    return questions, general
