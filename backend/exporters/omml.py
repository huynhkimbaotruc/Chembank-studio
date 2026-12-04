r"""LaTeX -> MathML (latex2mathml) -> OMML (mathml2omml): Equation gốc của Microsoft Word.

Kết quả là phần tử `<m:oMath>` chèn thẳng vào đoạn văn python-docx, mở bằng Word trên Windows
và macOS đều sửa được từng chỉ số / mũi tên (không phải ảnh, không phải mã thô).
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache

from docx.oxml import parse_xml

from backend.exporters.mhchem import _balanced, replace_ce

M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


# ---------------------------------------------------------------- tách văn bản
@dataclass
class Seg:
    kind: str  # 'text' | 'math' | 'img'
    value: str
    display: bool = False


_START_RE = re.compile(r"\$\$|\\\[|\\\(|\$|!\[[^\]]*\]\(([A-Za-z0-9_.\-]+)\)|\\ce\s*\{")


def segments(text: str) -> list[Seg]:
    """Tách văn bản câu hỏi thành các đoạn chữ / công thức / ảnh (cùng quy tắc với MathText)."""
    out: list[Seg] = []
    pos = 0
    buf: list[str] = []

    def flush():
        if buf:
            out.append(Seg("text", "".join(buf)))
            buf.clear()

    text = text or ""
    while pos < len(text):
        m = _START_RE.search(text, pos)
        if not m:
            buf.append(text[pos:])
            break
        tok = m.group(0)
        # bỏ qua \$ (đô-la đã thoát)
        if tok == "$" and m.start() > 0 and text[m.start() - 1] == "\\":
            buf.append(text[pos : m.end() - 2] + "$")
            pos = m.end()
            continue
        buf.append(text[pos : m.start()])
        end = -1
        if tok == "$$":
            end = text.find("$$", m.end())
            if end > 0:
                flush()
                out.append(Seg("math", text[m.end() : end], display=True))
                pos = end + 2
                continue
        elif tok in ("\\[", "\\("):
            closing = "\\]" if tok == "\\[" else "\\)"
            end = text.find(closing, m.end())
            if end > 0:
                flush()
                out.append(Seg("math", text[m.end() : end], display=tok == "\\["))
                pos = end + 2
                continue
        elif tok == "$":
            j = m.end()
            while j < len(text):
                if text[j] == "\\":
                    j += 2
                    continue
                if text[j] == "$":
                    break
                if text[j] == "\n":
                    j = len(text)
                    break
                j += 1
            if j < len(text):
                flush()
                out.append(Seg("math", text[m.end() : j]))
                pos = j + 1
                continue
        elif tok.startswith("!["):
            flush()
            out.append(Seg("img", m.group(1)))
            pos = m.end()
            continue
        else:  # \ce{...} đứng riêng ngoài $
            open_idx = m.end() - 1
            close = _balanced(text, open_idx)
            if close > 0:
                flush()
                out.append(Seg("math", text[m.start() : close + 1]))
                pos = close + 1
                continue
        # không tìm thấy phần đóng -> coi như chữ thường
        buf.append(tok)
        pos = m.end()
    flush()
    return out


def plain_length(text: str) -> int:
    """Độ dài hiển thị ước lượng (để chọn bố cục phương án 1/2/4 cột)."""
    n = 0
    for s in segments((text or "").strip()):
        if s.kind == "text":
            n += len(s.value)
        elif s.kind == "math":
            t = replace_ce(s.value)
            t = re.sub(r"\\(mathrm|text|operatorname)\b", "", t)
            t = re.sub(r"\\[a-zA-Z]+", "x", t)  # mỗi lệnh ~ 1 ký hiệu
            t = re.sub(r"[{}_^$\s]", "", t)
            n += max(1, int(len(t) * 0.9))
        else:
            n += 999  # có ảnh => luôn xuống dòng riêng
    return n


# ---------------------------------------------------------------- LaTeX -> OMML
_KATEX_FIXES = [
    (re.compile(r"\\tfrac\b"), r"\\frac"),
    (re.compile(r"\\degree\b"), r"^\\circ"),
    (re.compile(r"\\(lt)\b"), "<"),
    (re.compile(r"\\(gt)\b"), ">"),
    (re.compile(r"\\le\b"), r"\\leq"),
    (re.compile(r"\\ge\b"), r"\\geq"),
    (re.compile(r"\\textbf\b"), r"\\mathbf"),
    (re.compile(r"\\Delta(?=[A-Za-z])"), r"\\Delta "),
]


def normalize_tex(tex: str) -> str:
    tex = replace_ce(tex.strip())
    for rx, rep in _KATEX_FIXES:
        tex = rx.sub(rep, tex)
    return tex


@lru_cache(maxsize=4096)
def _omml_string(tex: str) -> str:
    from latex2mathml.converter import convert as to_mathml
    import mathml2omml

    mathml = to_mathml(normalize_tex(tex))
    omml = mathml2omml.convert(mathml)
    if not omml.lstrip().startswith("<m:oMath"):
        raise ValueError("Kết quả OMML không hợp lệ")
    # Khai báo namespace cho phần tử gốc
    return omml.replace("<m:oMath", f'<m:oMath xmlns:m="{M_NS}" xmlns:w="{W_NS}"', 1)


def latex_to_omml(tex: str):
    """Phần tử lxml `<m:oMath>` (tạo mới mỗi lần gọi). Lỗi => ValueError."""
    try:
        return parse_xml(_omml_string(tex))
    except Exception as e:  # noqa: BLE001
        raise ValueError(f"Không chuyển được công thức “{tex[:60]}”: {e}") from e


def math_para(omath):
    """Bọc `<m:oMath>` thành `<m:oMathPara>` (công thức riêng dòng, căn giữa)."""
    para = parse_xml(f'<m:oMathPara xmlns:m="{M_NS}"/>')
    para.append(omath)
    return para
