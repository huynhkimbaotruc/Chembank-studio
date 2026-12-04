"""Nạp cây phân loại + 12 câu hỏi mẫu + 1 đề mẫu khi database còn trống."""
from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.models import Exam, ExamQuestion, Question, TaxonomyNode
from backend.seed.curriculum import GRADES, HSG, LESSON_FORMS
from backend.services.smart_id_service import format_id


def _node(db: Session, parent: TaxonomyNode | None, code: str, name: str, order: int,
          kind: str | None = None) -> TaxonomyNode:
    node = TaxonomyNode(
        parent_id=parent.id if parent else None,
        level=(parent.level + 1) if parent else 1,
        code=code,
        name=name,
        kind=kind,
        sort_order=order,
    )
    db.add(node)
    db.flush()
    return node


def _add_kind_leaves(db: Session, parent: TaxonomyNode) -> None:
    _node(db, parent, "LT", "Lý thuyết", 0, kind="LT")
    _node(db, parent, "BT", "Bài tập", 1, kind="BT")


def seed_taxonomy(db: Session) -> dict[str, TaxonomyNode]:
    """Trả về map 'H10-C01-B01-D01-LT' -> node để gắn câu hỏi mẫu."""
    for gi, (gcode, gname, chapters) in enumerate(GRADES):
        grade = _node(db, None, gcode, gname, gi)
        for ci, (ccode, cname, lessons) in enumerate(chapters):
            chapter = _node(db, grade, ccode, cname, ci)
            for li, (lcode, lname) in enumerate(lessons):
                lesson = _node(db, chapter, lcode, lname, li)
                for fi, (fcode, fname) in enumerate(LESSON_FORMS.get((gcode, ccode, lcode), [])):
                    form = _node(db, lesson, fcode, fname, fi)
                    _add_kind_leaves(db, form)

    hcode, hname, topics = HSG
    hsg = _node(db, None, hcode, hname, len(GRADES))
    for ti, (tcode, tname, forms) in enumerate(topics):
        topic = _node(db, hsg, tcode, tname, ti)
        for fi, (fcode, fname) in enumerate(forms):
            form = _node(db, topic, fcode, fname, fi)
            _add_kind_leaves(db, form)

    db.flush()
    nodes = {n.id: n for n in db.scalars(select(TaxonomyNode)).all()}

    def path_code(n: TaxonomyNode) -> str:
        codes = []
        cur: TaxonomyNode | None = n
        while cur is not None:
            codes.append(cur.code)
            cur = nodes.get(cur.parent_id) if cur.parent_id else None
        return "-".join(reversed(codes))

    return {path_code(n): n for n in nodes.values()}


def _mcq(*opts: str) -> list[dict]:
    return [{"label": "ABCD"[i], "content": c} for i, c in enumerate(opts)]


def _tf(*items: tuple[str, bool]) -> list[dict]:
    return [{"label": "abcd"[i], "content": c, "is_true": t} for i, (c, t) in enumerate(items)]


# (đường dẫn nút LT/BT, dạng thức, mức độ, nội dung, options, đáp án, lời giải, tags)
SAMPLE_QUESTIONS = [
    (
        "H10-C01-B01-D01-LT", "MCQ", "NB",
        r"Trong hạt nhân nguyên tử, loại hạt mang điện tích dương là",
        _mcq("electron", "proton", "neutron", "proton và neutron"),
        "B",
        r"Hạt nhân gồm proton (mang điện tích $+1$) và neutron (không mang điện). Electron mang điện tích $-1$ và nằm ở lớp vỏ.",
        "nguyên tử, proton",
    ),
    (
        "H10-C01-B01-D02-BT", "SHORT", "VD",
        r"Nguyên tử X có tổng số hạt proton, neutron, electron là 40. Trong đó, số hạt mang điện nhiều hơn số hạt không mang điện là 12. Số khối của X là bao nhiêu?",
        [],
        "27",
        r"Gọi số proton = số electron $= Z$, số neutron $= N$. Ta có hệ:" "\n"
        r"$$\begin{cases} 2Z + N = 40 \\ 2Z - N = 12 \end{cases} \Rightarrow Z = 13,\ N = 14$$" "\n"
        r"Số khối $A = Z + N = 27$ (X là $\ce{Al}$).",
        "số hạt, số khối",
    ),
    (
        "H10-C05-B17-D01-BT", "MCQ", "VD",
        r"Cho phản ứng: $\ce{CH4(g) + 2O2(g) -> CO2(g) + 2H2O(l)}$." "\n"
        r"Biết enthalpy tạo thành chuẩn $\Delta_f H^\circ_{298}$ (kJ/mol) của $\ce{CH4(g)}$, $\ce{CO2(g)}$, $\ce{H2O(l)}$ lần lượt là $-74{,}9$; $-393{,}5$; $-285{,}8$. Biến thiên enthalpy chuẩn của phản ứng $\Delta_r H^\circ_{298}$ là",
        _mcq(r"$-890{,}2$ kJ", r"$-604{,}4$ kJ", r"$+890{,}2$ kJ", r"$-965{,}1$ kJ"),
        "A",
        r"$$\Delta_r H^\circ_{298} = \sum \Delta_f H^\circ_{298}(\text{sp}) - \sum \Delta_f H^\circ_{298}(\text{cđ})$$"
        r"$$= (-393{,}5) + 2\cdot(-285{,}8) - (-74{,}9) = -890{,}2\ \text{kJ}$$",
        "enthalpy, nhiệt phản ứng",
    ),
    (
        "H11-C01-B01-D01-LT", "TF", "TH",
        r"Xét cân bằng tổng hợp ammonia: $\ce{N2(g) + 3H2(g) <=> 2NH3(g)}$ $\quad \Delta_r H^\circ_{298} = -92\ \text{kJ}$.",
        _tf(
            (r"Khi tăng nhiệt độ, cân bằng chuyển dịch theo chiều nghịch.", True),
            (r"Khi tăng áp suất chung của hệ, cân bằng chuyển dịch theo chiều thuận.", True),
            (r"Thêm chất xúc tác iron làm tăng hiệu suất tạo thành $\ce{NH3}$.", False),
            (r"Biểu thức hằng số cân bằng là $K_C = \dfrac{[\ce{NH3}]^2}{[\ce{N2}][\ce{H2}]^3}$.", True),
        ),
        "",
        r"a) Đúng – phản ứng thuận tỏa nhiệt, tăng nhiệt độ cân bằng chuyển dịch theo chiều thu nhiệt (nghịch)." "\n"
        r"b) Đúng – chiều thuận làm giảm số mol khí ($4 \to 2$)." "\n"
        r"c) Sai – xúc tác chỉ làm tăng tốc độ, không làm chuyển dịch cân bằng." "\n"
        r"d) Đúng.",
        "cân bằng, Le Chatelier",
    ),
    (
        "H11-C01-B02-D01-BT", "SHORT", "VD",
        r"Trộn 100 mL dung dịch $\ce{HCl}$ 0,1 M với 100 mL dung dịch $\ce{NaOH}$ 0,08 M, thu được 200 mL dung dịch X. Giá trị pH của dung dịch X là bao nhiêu?",
        [],
        "2",
        r"$n_{\ce{H+}} = 0{,}01$ mol; $n_{\ce{OH-}} = 0{,}008$ mol $\Rightarrow n_{\ce{H+}\,\text{dư}} = 0{,}002$ mol." "\n"
        r"$[\ce{H+}] = \dfrac{0{,}002}{0{,}2} = 0{,}01\ \text{M} \Rightarrow \text{pH} = 2$.",
        "pH, trung hòa",
    ),
    (
        "H11-C02-B04-D01-LT", "MCQ", "NB",
        r"Ở điều kiện thường, nitrogen ($\ce{N2}$) khá trơ về mặt hóa học là do",
        _mcq(
            r"nitrogen có độ âm điện lớn",
            r"phân tử $\ce{N2}$ có liên kết ba bền vững",
            r"nitrogen có bán kính nguyên tử nhỏ",
            r"phân tử $\ce{N2}$ không phân cực",
        ),
        "B",
        r"Phân tử $\ce{N#N}$ chứa liên kết ba với năng lượng liên kết rất lớn ($\approx 945$ kJ/mol) nên khó bị phá vỡ ở điều kiện thường.",
        "nitrogen",
    ),
    (
        "H11-C04-B15-D01-BT", "MCQ", "TH",
        r"Đốt cháy hoàn toàn 0,1 mol một alkane X thu được 0,4 mol $\ce{CO2}$. Công thức phân tử của X là",
        _mcq(r"$\ce{C3H8}$", r"$\ce{C4H8}$", r"$\ce{C4H10}$", r"$\ce{C5H12}$"),
        "C",
        r"Số nguyên tử C $= \dfrac{n_{\ce{CO2}}}{n_X} = 4$. Alkane có công thức $\ce{C_nH_{2n+2}}$ $\Rightarrow$ X là $\ce{C4H10}$.",
        "alkane, đốt cháy",
    ),
    (
        "H12-C01-B01-D01-LT", "TF", "TH",
        r"Cho các phát biểu về ester:",
        _tf(
            (r"Nhiều ester có mùi thơm dễ chịu, được dùng làm hương liệu.", True),
            (r"Phản ứng thủy phân ester trong môi trường kiềm là phản ứng thuận nghịch.", False),
            (r"Ethyl acetate có công thức cấu tạo $\ce{CH3COOC2H5}$.", True),
            (r"Nhiệt độ sôi của ester cao hơn carboxylic acid có cùng số nguyên tử carbon.", False),
        ),
        "",
        r"b) Sai – thủy phân trong kiềm (xà phòng hóa) là phản ứng một chiều." "\n"
        r"d) Sai – ester không tạo liên kết hydrogen liên phân tử nên nhiệt độ sôi thấp hơn acid tương ứng.",
        "ester",
    ),
    (
        "H12-C05-B15-D01-BT", "SHORT", "VD",
        r"Cho thế điện cực chuẩn: $E^\circ_{\ce{Zn^2+/Zn}} = -0{,}76$ V; $E^\circ_{\ce{Cu^2+/Cu}} = +0{,}34$ V. Sức điện động chuẩn của pin điện hóa Zn–Cu là bao nhiêu volt?",
        [],
        "1,10",
        r"$$E^\circ_{\text{pin}} = E^\circ_{(+)} - E^\circ_{(-)} = 0{,}34 - (-0{,}76) = 1{,}10\ \text{V}$$",
        "pin điện hóa, sức điện động",
    ),
    (
        "H12-C06-B19-D01-BT", "ESSAY", "VDC",
        r"Hòa tan hoàn toàn 12 gam hỗn hợp X gồm $\ce{Fe}$ và $\ce{Cu}$ (tỉ lệ mol 1 : 1) bằng dung dịch $\ce{HNO3}$ dư, thu được $V$ lít khí $\ce{NO}$ (sản phẩm khử duy nhất, ở đkc) và dung dịch Y." "\n"
        r"a) Tính $V$." "\n"
        r"b) Tính khối lượng muối có trong dung dịch Y.",
        [],
        r"a) $V \approx 4{,}13$ L; b) $m_{\text{muối}} = 43{,}0$ g",
        r"Gọi $n_{\ce{Fe}} = n_{\ce{Cu}} = x \Rightarrow 56x + 64x = 12 \Rightarrow x = 0{,}1$." "\n"
        r"Bảo toàn electron: $3n_{\ce{Fe}} + 2n_{\ce{Cu}} = 3n_{\ce{NO}} \Rightarrow n_{\ce{NO}} = \dfrac{0{,}5}{3} \approx 0{,}1667$ mol." "\n"
        r"$V = 0{,}1667 \times 24{,}79 \approx 4{,}13$ L." "\n"
        r"$m_{\text{muối}} = m_{\ce{Fe(NO3)3}} + m_{\ce{Cu(NO3)2}} = 0{,}1\cdot 242 + 0{,}1\cdot 188 = 43{,}0$ g.",
        "bảo toàn electron, HNO3",
    ),
    (
        "HSG-DH-D01-BT", "ESSAY", "VDC",
        r"Cho $E^\circ_{\ce{MnO4^-/Mn^2+}} = 1{,}51$ V. Viết phương trình Nernst cho cặp $\ce{MnO4^-/Mn^2+}$ và tính thế điện cực ở $25^\circ$C khi $[\ce{MnO4^-}] = [\ce{Mn^2+}] = 1$ M và pH $= 2$.",
        [],
        r"$E \approx 1{,}32$ V",
        r"Bán phản ứng: $\ce{MnO4^- + 8H+ + 5e- <=> Mn^2+ + 4H2O}$" "\n"
        r"$$E = E^\circ + \frac{0{,}0592}{5}\log\frac{[\ce{MnO4^-}][\ce{H+}]^8}{[\ce{Mn^2+}]}$$" "\n"
        r"$$E = 1{,}51 - \frac{0{,}0592 \cdot 8}{5}\,\text{pH} = 1{,}51 - 0{,}0947 \cdot 2 \approx 1{,}32\ \text{V}$$",
        "Nernst, điện hóa",
    ),
    (
        "HSG-PC-D01-LT", "MCQ", "VD",
        r"Trong phức chất $\ce{[Co(NH3)4Cl2]Cl}$, số oxi hóa của nguyên tử trung tâm và số phối trí lần lượt là",
        _mcq(r"$+3$ và 6", r"$+2$ và 6", r"$+3$ và 4", r"$+1$ và 6"),
        "A",
        r"Cầu nội $\ce{[Co(NH3)4Cl2]^+}$: $x + 4\cdot 0 + 2\cdot(-1) = +1 \Rightarrow x = +3$." "\n"
        r"Số phối trí $= 4\ (\ce{NH3}) + 2\ (\ce{Cl^-}) = 6$.",
        "phức chất, số phối trí",
    ),
]

SAMPLE_EXAM_PICKS = [0, 3, 5, 8]  # chỉ số trong SAMPLE_QUESTIONS


def seed_if_empty(db: Session) -> bool:
    if db.scalar(select(func.count()).select_from(TaxonomyNode)):
        return False

    leaves = seed_taxonomy(db)
    created: list[Question] = []
    for path, qtype, level, content, options, answer, solution, tags in SAMPLE_QUESTIONS:
        node = leaves[path]
        seq = sum(1 for q in created if q.node_id == node.id) + 1
        q = Question(
            smart_id=format_id(path, seq),
            seq=seq,
            node_id=node.id,
            qtype=qtype,
            level=level,
            category=node.kind or "LT",
            content=content,
            options=options,
            answer=answer,
            solution=solution,
            images=[],
            tags=tags,
            source="ChemBank Studio – câu hỏi mẫu",
        )
        db.add(q)
        db.flush()
        created.append(q)

    exam = Exam(title="Đề mẫu – Kiểm tra 15 phút", description="Đề tạo sẵn để minh họa thống kê 'Đã dùng'.")
    exam.items = [ExamQuestion(question_id=created[i].id, position=pos) for pos, i in enumerate(SAMPLE_EXAM_PICKS)]
    db.add(exam)
    db.commit()
    return True
