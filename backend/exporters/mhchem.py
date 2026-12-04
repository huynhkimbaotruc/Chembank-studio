r"""Dịch cú pháp mhchem `\ce{...}` sang LaTeX thuần để latex2mathml hiểu được.

Hỗ trợ tập con thường gặp trong đề Hóa THPT:
- Công thức: `H2SO4`, `Fe2(SO4)3`, `CuSO4.5H2O`, `[Cu(NH3)4]^2+`, ion `SO4^2-`, `Fe^{3+}`, `OH-`, `NH4+`
- Hệ số: `2H2`, `1/2O2`; trạng thái `(s) (l) (g) (aq)`
- Mũi tên: `->`, `<-`, `<->`, `<=>`, `<=>>`, `<<=>`, có điều kiện `->[t^\circ][xt]`
- Kết tủa / khí: ` v `, ` ^ `; dấu `+`, `=`; đoạn `$...$` giữ nguyên
"""
from __future__ import annotations

import re

ARROWS = {
    "<=>>": r"\rightleftharpoons",
    "<<=>": r"\rightleftharpoons",
    "<=>": r"\rightleftharpoons",
    "<->": r"\leftrightarrow",
    "->": r"\longrightarrow",
    "<-": r"\longleftarrow",
    "=": "=",
}
STATES = ("(s)", "(l)", "(g)", "(aq)", "(r)", "(k)", "(dd)")


def _balanced(s: str, i: int, open_ch: str = "{", close_ch: str = "}") -> int:
    """Vị trí ký tự đóng tương ứng với ký tự mở tại s[i] (-1 nếu thiếu)."""
    depth = 0
    j = i
    while j < len(s):
        c = s[j]
        if c == "\\":
            j += 2
            continue
        if c == open_ch:
            depth += 1
        elif c == close_ch:
            depth -= 1
            if depth == 0:
                return j
        j += 1
    return -1


def _escape_text(s: str) -> str:
    return re.sub(r"([{}%#&_])", r"\\\1", s)


def _charge(ch: str) -> str:
    ch = ch.strip("{}")
    return "^{" + ch + "}"


def _formula(tok: str) -> str:
    """Một 'chất' (không chứa khoảng trắng)."""
    if not tok:
        return ""
    # Từ thuần chữ thường / có dấu tiếng Việt (VD 'đặc', 'xt', 'loãng') -> văn bản
    if re.fullmatch(r"[a-zà-ỹđ.,;:!]+", tok, flags=re.IGNORECASE) and not re.search(r"[A-Z]", tok):
        return r"\text{ " + _escape_text(tok) + "}"  # khoảng trắng: tách khỏi công thức đứng trước
    state = ""
    for st in STATES:
        if tok.endswith(st) and len(tok) > len(st):
            state, tok = r"\text{" + st + "}", tok[: -len(st)]
            break
    out: list[str] = []
    i = 0
    n = len(tok)
    # Hệ số đầu chất: 2, 10, 1/2, 0,5
    m = re.match(r"(\d+/\d+|\d+(?:[.,]\d+)?)(?=[A-Z(\[])", tok)
    if m:
        coef = m.group(1)
        if "/" in coef:
            a, b = coef.split("/")
            out.append(rf"\frac{{{a}}}{{{b}}}")
        else:
            out.append(coef.replace(",", "{,}"))
        i = m.end()
    prev_atom = False  # ký tự trước là nguyên tố / ngoặc đóng => số tiếp theo là chỉ số dưới
    while i < n:
        c = tok[i]
        if c.isupper():
            j = i + 1
            while j < n and tok[j].islower():
                j += 1
            out.append(tok[i:j])
            i = j
            prev_atom = True
        elif c.isdigit():
            j = i
            while j < n and tok[j].isdigit():
                j += 1
            digits = tok[i:j]
            # Theo mhchem: số sau nguyên tố luôn là chỉ số dưới (NH4+ -> NH_4^+); điện tích nhiều
            # đơn vị phải viết Fe^3+ hoặc Fe^{3+}.
            if prev_atom:
                out.append("_{" + digits + "}")
                i = j
            else:
                out.append(digits)  # hệ số sau dấu chấm của muối ngậm nước: CuSO4.5H2O
                i = j
            prev_atom = False
        elif c == "^":
            if i + 1 < n and tok[i + 1] == "{":
                k = _balanced(tok, i + 1)
                k = k if k > 0 else n - 1
                out.append(_charge(tok[i + 1 : k + 1]))
                i = k + 1
            else:
                m2 = re.match(r"\^(\d*[+\-]|\d+|[a-zA-Z\\]+)", tok[i:])
                if m2:
                    out.append("^{" + m2.group(1) + "}")
                    i += m2.end()
                else:
                    i += 1
            prev_atom = False
        elif c in "+-" and i == n - 1 and out:
            out.append(_charge(c))
            i += 1
        elif c in "+-" and i + 1 < n and tok[i + 1] in "+-" and i + 2 == n:
            out.append(_charge(tok[i:]))
            i = n
        elif c in "([":
            out.append(c)
            i += 1
            prev_atom = False
        elif c in ")]":
            out.append(c)
            i += 1
            prev_atom = True
        elif c in ".*·":
            out.append(r"\cdot ")
            i += 1
            prev_atom = False
        elif c == "$":
            k = tok.find("$", i + 1)
            k = k if k > 0 else n
            out.append(tok[i + 1 : k])
            i = k + 1
        elif c == "\\":
            m3 = re.match(r"\\[a-zA-Z]+", tok[i:])
            seg = m3.group(0) if m3 else tok[i : i + 2]
            out.append(seg + " ")
            i += len(seg)
        else:
            out.append(_escape_text(c) if c in "{}%#&_" else c)
            i += 1
            prev_atom = c.islower()
    # Bọc cả chất trong \mathrm{} => mọi ký hiệu nguyên tố (kể cả 1 chữ cái: H, O, S) in đứng
    return r"\mathrm{" + "".join(out) + "}" + state


def _condition(s: str) -> str:
    s = s.strip()
    if not s:
        return ""
    if "$" in s:
        return s.replace("$", "")
    # Điều kiện có thể là công thức (H2SO4 đặc) hoặc LaTeX (t^\circ)
    if "\\" in s or "^" in s and not re.search(r"[A-Z]", s):
        return s
    return ce_to_latex(s)


_ARROW_KEYS = sorted(ARROWS, key=len, reverse=True)


def ce_to_latex(src: str) -> str:
    src = src.strip()
    out: list[str] = []
    i = 0
    n = len(src)
    while i < n:
        c = src[i]
        if c.isspace():
            i += 1
            continue
        # Mũi tên (kèm điều kiện [trên][dưới])
        arr = next((a for a in _ARROW_KEYS if src.startswith(a, i)), None)
        if arr:
            i += len(arr)
            conds: list[str] = []
            while i < n and src[i] == "[" and len(conds) < 2:
                k = _balanced(src, i, "[", "]")
                if k < 0:
                    break
                conds.append(_condition(src[i + 1 : k]))
                i = k + 1
            base = ARROWS[arr]
            if conds and arr in ("->", "<-"):
                cmd = r"\xrightarrow" if arr == "->" else r"\xleftarrow"
                above = conds[0]
                below = conds[1] if len(conds) > 1 else ""
                out.append(f"{cmd}[{below}]{{{above}}}" if below else f"{cmd}{{{above}}}")
            elif conds:
                above = conds[0]
                below = conds[1] if len(conds) > 1 else ""
                core = rf"\overset{{{above}}}{{{base}}}" if above else base
                out.append(rf"\underset{{{below}}}{{{core}}}" if below else core)
            else:
                out.append(base)
            continue
        # Lấy 1 token tới khoảng trắng (giữ nguyên nhóm {...} và $...$)
        j = i
        while j < n and not src[j].isspace():
            if src[j] == "{":
                k = _balanced(src, j)
                j = k + 1 if k > 0 else n
            elif src[j] == "$":
                k = src.find("$", j + 1)
                j = k + 1 if k > 0 else n
            else:
                j += 1
        tok = src[i:j]
        i = j
        if tok == "+":
            out.append("+")
        elif tok == "^":
            out.append(r"\uparrow")
        elif tok == "v":
            out.append(r"\downarrow")
        else:
            # mũi tên dính liền chất: 'A->B'
            parts = re.split(r"(<=>>|<<=>|<=>|<->|->|<-)", tok)
            for p in parts:
                if p in ARROWS:
                    out.append(ARROWS[p])
                elif p:
                    out.append(_formula(p))
    return " ".join(out)


CE_START = re.compile(r"\\ce\s*\{")


def replace_ce(tex: str) -> str:
    """Thay mọi `\\ce{...}` trong một đoạn LaTeX bằng LaTeX thuần."""
    out: list[str] = []
    pos = 0
    while True:
        m = CE_START.search(tex, pos)
        if not m:
            out.append(tex[pos:])
            break
        open_idx = m.end() - 1
        close = _balanced(tex, open_idx)
        if close < 0:
            out.append(tex[pos:])
            break
        out.append(tex[pos : m.start()])
        out.append("{" + ce_to_latex(tex[open_idx + 1 : close]) + "}")
        pos = close + 1
    return "".join(out)
