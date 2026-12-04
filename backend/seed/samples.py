"""Sinh file mẫu data/samples/sample_import.docx và sample_import.json (chạy khi khởi động nếu thiếu).

File Word mẫu minh họa đủ các quy tắc nhận diện: PHẦN I-IV, "Câu n.", thẻ [ID: ...],
thẻ metadata, phương án trên 1 dòng (tab) / nhiều dòng / trong bảng, đáp án qua chữ đỏ-đậm /
gạch chân / dòng "Đáp án:", mệnh đề Đúng-Sai, ảnh nhúng, và vài lỗi cố ý để thấy cảnh báo.
"""
from __future__ import annotations

import io
import json

from backend.config import SAMPLES_DIR

DOCX_NAME = "sample_import.docx"
JSON_NAME = "sample_import.json"
SAMPLE_VERSION = "2"  # tăng khi đổi nội dung mẫu để tự sinh lại


# ---------------------------------------------------------------- hình minh họa
def _apparatus_png() -> bytes:
    from PIL import Image, ImageDraw

    W, H = 900, 520
    im = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(im)
    ink = (30, 41, 59)
    # Bình cầu + đèn cồn
    d.ellipse((120, 200, 300, 380), outline=ink, width=5)
    d.rectangle((190, 120, 230, 210), outline="white", fill="white")
    d.line((190, 120, 190, 210), fill=ink, width=5)
    d.line((230, 120, 230, 210), fill=ink, width=5)
    d.polygon([(170, 440), (250, 440), (235, 400), (185, 400)], outline=ink, width=4)
    d.polygon([(200, 400), (220, 400), (210, 385)], fill=(234, 88, 12))
    d.text((150, 455), "dd HCl dac + MnO2", fill=ink)
    # Ống dẫn khí
    d.line((230, 140, 520, 140), fill=ink, width=5)
    d.line((520, 140, 520, 330), fill=ink, width=5)
    # Bình thu khí
    d.rectangle((460, 250, 640, 440), outline=ink, width=5)
    d.line((470, 330, 630, 330), fill=(14, 165, 233), width=3)
    d.text((475, 455), "Binh thu khi Cl2", fill=ink)
    d.text((300, 110), "-> khi Cl2", fill=(22, 163, 74))
    return _png(im)


def _rate_graph_png() -> bytes:
    from PIL import Image, ImageDraw

    W, H = 800, 500
    im = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(im)
    ink = (30, 41, 59)
    ox, oy = 80, 430
    d.line((ox, oy, 760, oy), fill=ink, width=3)
    d.line((ox, oy, ox, 40), fill=ink, width=3)
    d.text((700, 445), "t (s)", fill=ink)
    d.text((20, 40), "V (mL)", fill=ink)
    pts = []
    for i in range(0, 61):
        t = i / 60
        v = 1 - (1 - t) ** 3
        pts.append((ox + t * 640, oy - v * 330))
    d.line(pts, fill=(37, 99, 235), width=5)
    d.line((ox, oy - 330, 760, oy - 330), fill=(148, 163, 184), width=1)
    d.text((ox + 10, oy - 352), "V max", fill=(100, 116, 139))
    return _png(im)


def _png(im) -> bytes:
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    return buf.getvalue()


# ---------------------------------------------------------------- docx
def _build_docx(path) -> None:
    from docx import Document
    from docx.enum.text import WD_UNDERLINE
    from docx.shared import Cm, Pt, RGBColor

    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(12)

    def p(*parts):
        """parts: str hoặc (str, {'bold','red','underline'})"""
        para = doc.add_paragraph()
        for part in parts:
            text, fmt = (part, set()) if isinstance(part, str) else part
            run = para.add_run(text)
            if "bold" in fmt:
                run.bold = True
            if "red" in fmt:
                run.font.color.rgb = RGBColor(0xFF, 0x00, 0x00)
            if "underline" in fmt:
                run.underline = WD_UNDERLINE.SINGLE
        return para

    RED = {"bold", "red"}
    U = {"underline"}
    B = {"bold"}

    title = doc.add_paragraph()
    r = title.add_run("ĐỀ MẪU IMPORT – CHEMBANK STUDIO")
    r.bold = True
    r.font.size = Pt(14)
    p("Hướng dẫn: mỗi câu bắt đầu bằng 'Câu n.'; công thức gõ LaTeX trong $...$; đáp án có thể tô đỏ, gạch chân hoặc ghi dòng 'Đáp án:'.")

    # ---------------- PHẦN I
    p(("PHẦN I. Câu trắc nghiệm nhiều phương án lựa chọn", B))

    p(("Câu 1. ", B), "[Mức độ: Nhận biết] [Loại: Lý thuyết] [Mã nhánh: H11-C02-B08] [Dạng: Tính chất của sulfuric acid] ",
      r"Kim loại nào sau đây KHÔNG tan trong dung dịch $\ce{H2SO4}$ loãng?")
    p("A. $\\ce{Fe}$\tB. $\\ce{Zn}$\t", ("C. $\\ce{Cu}$", RED), "\tD. $\\ce{Mg}$")
    p("Lời giải: $\\ce{Cu}$ đứng sau $\\ce{H}$ trong dãy hoạt động hóa học nên không đẩy được $\\ce{H2}$ ra khỏi acid loãng.")

    p(("Câu 2. ", B), "[Mức độ: Thông hiểu] [Loại: Lý thuyết] [Mã nhánh: H10-C07-B21] [Dạng: Điều chế halogen] ",
      "Cho sơ đồ điều chế khí chlorine trong phòng thí nghiệm như hình vẽ:")
    doc.add_picture(io.BytesIO(_apparatus_png()), width=Cm(11))
    p("Phương trình hóa học xảy ra trong bình cầu là")
    p("A. $\\ce{2HCl -> H2 + Cl2}$")
    p("B. $\\ce{MnO2 + 2HCl -> MnCl2 + H2O}$")
    p(("C. $\\ce{MnO2 + 4HCl ->[t^\\circ] MnCl2 + Cl2 ^ + 2H2O}$", U))
    p("D. $\\ce{2KMnO4 -> K2MnO4 + MnO2 + O2}$")
    p("Lời giải: $\\ce{MnO2}$ oxi hóa $\\ce{HCl}$ đặc khi đun nóng, giải phóng khí $\\ce{Cl2}$ màu vàng lục.")

    p("[ID: HSG-DP-D01-BT-0001] [Mức độ: Vận dụng] [Loại: Bài tập] ",
      "Điện phân dung dịch $\\ce{CuSO4}$ với điện cực trơ, cường độ dòng điện $I = 5\\ \\text{A}$ trong 1930 giây. Khối lượng $\\ce{Cu}$ thu được ở catot là")
    table = doc.add_table(rows=1, cols=4)
    for cell, txt in zip(table.rows[0].cells, ["A. 1,6 gam", "B. 3,2 gam", "C. 6,4 gam", "D. 0,8 gam"]):
        cell.text = txt
    p("Đáp án: B")
    p("Lời giải: $$m = \\frac{A \\cdot I \\cdot t}{n \\cdot F} = \\frac{64 \\cdot 5 \\cdot 1930}{2 \\cdot 96500} = 3{,}2\\ \\text{g}$$")

    # ---------------- PHẦN II
    p(("PHẦN II. Câu trắc nghiệm đúng sai", B))
    p(("Câu 4. ", B), "[Mức độ: Thông hiểu] [Mã nhánh: H10-C06-B19] [Dạng: Yếu tố ảnh hưởng tốc độ phản ứng] ",
      "Cho phản ứng $\\ce{CaCO3(s) + 2HCl(aq) -> CaCl2(aq) + CO2(g) + H2O(l)}$. Thể tích khí thoát ra theo thời gian như đồ thị:")
    doc.add_picture(io.BytesIO(_rate_graph_png()), width=Cm(10))
    p("a) Tốc độ phản ứng giảm dần theo thời gian.")
    p("b) Dùng $\\ce{CaCO3}$ dạng bột thì tốc độ phản ứng chậm hơn dạng viên.")
    p("c) Tăng nhiệt độ làm tăng tốc độ phản ứng.")
    p("d) Thể tích khí cực đại phụ thuộc vào kích thước hạt $\\ce{CaCO3}$.")
    p("Đáp án: a) Đ   b) S   c) Đ   d) S")
    p("Lời giải: Bột có diện tích tiếp xúc lớn hơn nên phản ứng nhanh hơn; lượng khí cực đại chỉ phụ thuộc lượng chất phản ứng.")

    p(("Câu 5. ", B), "[Mức độ: Vận dụng] [Mã nhánh: H11-C01-B02] [Dạng: pH dung dịch] ",
      "Xét dung dịch $\\ce{CH3COOH}$ 0,1 M ($K_a = 1{,}8 \\cdot 10^{-5}$). (Mệnh đề đúng được in đậm-đỏ.)")
    p("a) ", ("Dung dịch có pH lớn hơn 1.", RED))
    p("b) Nồng độ ion $\\ce{H+}$ bằng 0,1 M.")
    p("c) ", ("Pha loãng dung dịch thì độ điện li tăng.", RED))
    p("d) Thêm $\\ce{CH3COONa}$ thì pH giảm.")

    # ---------------- PHẦN III
    p(("PHẦN III. Câu trắc nghiệm trả lời ngắn", B))
    p(("Câu 6. ", B), "[Mức độ: Vận dụng] [Mã nhánh: H10-C04-B15] [Dạng: Cân bằng phản ứng oxi hóa – khử] ",
      "Cho phản ứng: $\\ce{Cu + HNO3 -> Cu(NO3)2 + NO + H2O}$. Tổng hệ số (nguyên, tối giản) của các chất trong phương trình là bao nhiêu?")
    p("Đáp án: 20")
    p("Lời giải: $\\ce{3Cu + 8HNO3 -> 3Cu(NO3)2 + 2NO + 4H2O}$ → tổng hệ số $3 + 8 + 3 + 2 + 4 = 20$.")

    p(("Câu 7. ", B), "[Mức độ: Vận dụng] [Mã nhánh: H11-C04-B15] [Dạng: Phản ứng đốt cháy alkane] ",
      "Đốt cháy hoàn toàn 2,24 lít propane (đkc) cần bao nhiêu lít $\\ce{O2}$ (đkc)?")
    p("Đáp án: 12,395")
    p("Lời giải: $n_{\\ce{O2}} = 5 \\cdot n_{\\ce{C3H8}}$ … (đáp số cố ý dài hơn 4 ký tự để thấy cảnh báo).")

    p(("Câu 8. ", B), "[Mức độ: Thông hiểu] Số đồng phân cấu tạo alkene ứng với công thức $\\ce{C4H8}$ là bao nhiêu? (câu cố ý thiếu đáp án)")

    # ---------------- PHẦN IV
    p(("PHẦN IV. Tự luận", B))
    p(("Câu 9. ", B), "[Mức độ: Vận dụng cao] [Loại: Bài tập] [Mã nhánh: H12-C05-B16] [Dạng: Điện phân dung dịch] ",
      "Điện phân 200 mL dung dịch chứa $\\ce{CuSO4}$ 0,1 M và $\\ce{NaCl}$ 0,1 M (điện cực trơ, màng ngăn xốp) với $I = 2\\ \\text{A}$.")
    p("a) Viết các bán phản ứng xảy ra ở mỗi điện cực theo thứ tự.")
    p("b) Tính thời gian cần thiết để $\\ce{Cu^2+}$ bị điện phân hết.")
    p("Hướng dẫn chấm:")
    p("a) Catot: $\\ce{Cu^2+ + 2e -> Cu}$, sau đó $\\ce{2H2O + 2e -> H2 + 2OH-}$; Anot: $\\ce{2Cl- -> Cl2 + 2e}$, sau đó $\\ce{2H2O -> O2 + 4H+ + 4e}$. (1,0 điểm)")
    p("b) $n_e = 2 n_{\\ce{Cu^2+}} = 0{,}04$ mol $\\Rightarrow t = \\dfrac{n_e F}{I} = \\dfrac{0{,}04 \\cdot 96500}{2} = 1930$ s. (1,0 điểm)")

    p(("Câu 10. ", B), "[Mức độ: Thông hiểu] [Dạng thức: Tự luận] Viết công thức tính hằng số cân bằng: $K_C = \\frac{[C]^c[D]^d}{[A]^a[B]^b$ (công thức cố ý lỗi thiếu ngoặc để thấy cảnh báo LaTeX).")
    p("Lời giải: $K_C = \\dfrac{[C]^c[D]^d}{[A]^a[B]^b}$")

    doc.save(path)


# ---------------------------------------------------------------- json
SAMPLE_JSON = {
    "questions": [
        {
            "qtype": "MCQ", "level": "NB", "category": "LT", "node_path": "H12-C03-B08", "form": "Tính base của amine",
            "content": "Chất nào sau đây có tính base mạnh nhất?",
            "options": ["$\\ce{NH3}$", "$\\ce{CH3NH2}$", "$\\ce{C6H5NH2}$", "$\\ce{(C6H5)2NH}$"],
            "answer": "B",
            "solution": "Gốc alkyl đẩy electron làm tăng mật độ electron trên N nên $\\ce{CH3NH2}$ có tính base mạnh nhất.",
            "tags": "amine, tính base",
        },
        {
            "dang_thuc": "Đúng/Sai", "muc_do": "Thông hiểu", "loai": "Lý thuyết", "ma_nhanh": "H12-C02-B04", "dang": "Tính chất glucose",
            "noi_dung": "Cho các phát biểu về glucose ($\\ce{C6H12O6}$):",
            "phuong_an": [
                {"label": "a", "content": "Glucose có phản ứng tráng bạc.", "is_true": True},
                {"label": "b", "content": "Glucose là disaccharide.", "is_true": False},
                {"label": "c", "content": "Glucose hòa tan $\\ce{Cu(OH)2}$ ở nhiệt độ thường.", "is_true": True},
                {"label": "d", "content": "Glucose bị thủy phân trong môi trường acid.", "is_true": False},
            ],
            "loi_giai": "Glucose là monosaccharide nên không bị thủy phân.",
        },
        {
            "qtype": "TF", "level": "VD", "category": "BT", "node_path": "H10-C05-B17", "form": "Tính biến thiên enthalpy phản ứng",
            "content": "Cho $\\Delta_f H^\\circ_{298}(\\ce{NH3(g)}) = -45{,}9$ kJ/mol.",
            "options": [
                "Phản ứng tạo thành $\\ce{NH3}$ từ đơn chất là phản ứng tỏa nhiệt.",
                "$\\Delta_r H^\\circ_{298}$ của $\\ce{N2 + 3H2 -> 2NH3}$ là $-91{,}8$ kJ.",
                "$\\ce{NH3}$ kém bền nhiệt hơn các đơn chất tạo nên nó.",
                "Phân hủy 1 mol $\\ce{NH3}$ thu vào 45,9 kJ.",
            ],
            "answer": "ĐĐSĐ",
            "solution": "$\\Delta_f H < 0$ ⇒ $\\ce{NH3}$ bền hơn đơn chất.",
        },
        {
            "qtype": "SHORT", "level": "VD", "category": "BT", "node_path": "H11-C01-B02", "form": "pH dung dịch",
            "content": "Dung dịch $\\ce{NaOH}$ 0,001 M có pH bằng bao nhiêu?",
            "answer": "11",
            "solution": "$[\\ce{OH-}] = 10^{-3} \\Rightarrow \\text{pOH} = 3 \\Rightarrow \\text{pH} = 11$.",
        },
        {
            "qtype": "Tự luận", "level": "VDC", "category": "BT", "node_path": "HSG-CCHC", "form": "Thế nucleophile SN1/SN2",
            "smart_id": "HSG-CCHC-D01-BT-0101",
            "content": "So sánh cơ chế $S_N1$ và $S_N2$ khi cho 2-bromo-2-methylpropane và 1-bromobutane tác dụng với dung dịch $\\ce{NaOH}$. Giải thích.",
            "solution": "- Dẫn xuất bậc III phản ứng theo $S_N1$ (qua carbocation bền) — 1,0 điểm.\n- Dẫn xuất bậc I phản ứng theo $S_N2$ (ít cản trở không gian) — 1,0 điểm.",
        },
    ]
}


def ensure_samples(force: bool = False) -> None:
    marker = SAMPLES_DIR / ".version"
    current = marker.read_text(encoding="utf-8").strip() if marker.exists() else ""
    docx_path, json_path = SAMPLES_DIR / DOCX_NAME, SAMPLES_DIR / JSON_NAME
    if not force and current == SAMPLE_VERSION and docx_path.exists() and json_path.exists():
        return
    _build_docx(docx_path)
    json_path.write_text(json.dumps(SAMPLE_JSON, ensure_ascii=False, indent=2), encoding="utf-8")
    marker.write_text(SAMPLE_VERSION, encoding="utf-8")
