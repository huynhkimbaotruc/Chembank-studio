"""Xuất đề thi ra văn bản thuần (giữ nguyên mã LaTeX) — dùng để sao chép nhanh."""
from __future__ import annotations

from backend.models import Exam, Question

QTYPE_LABEL = {
    "MCQ": "PHẦN I. Câu trắc nghiệm nhiều phương án lựa chọn",
    "TF": "PHẦN II. Câu trắc nghiệm đúng sai",
    "SHORT": "PHẦN III. Câu trắc nghiệm trả lời ngắn",
    "ESSAY": "PHẦN IV. Tự luận",
}
QTYPE_ORDER = ["MCQ", "TF", "SHORT", "ESSAY"]


def _format_question(n: int, q: Question, with_answer: bool) -> str:
    lines = [f"Câu {n}. [{q.smart_id}] {q.content}"]
    for opt in q.options or []:
        label = opt.get("label", "")
        sep = ")" if q.qtype == "TF" else "."
        lines.append(f"   {label}{sep} {opt.get('content', '')}")
    if with_answer:
        if q.qtype == "TF":
            truth = ", ".join(
                f"{o.get('label')}-{'Đ' if o.get('is_true') else 'S'}" for o in q.options or []
            )
            lines.append(f"   → Đáp án: {truth}")
        elif q.answer:
            lines.append(f"   → Đáp án: {q.answer}")
    return "\n".join(lines)


def export_exam_text(exam: Exam, with_answer: bool = False) -> str:
    questions = [item.question for item in exam.items]
    out = [exam.title.upper()]
    if exam.description:
        out.append(exam.description)
    n = 0
    for qtype in QTYPE_ORDER:
        group = [q for q in questions if q.qtype == qtype]
        if not group:
            continue
        out.append("")
        out.append(QTYPE_LABEL[qtype])
        for q in group:
            n += 1
            out.append(_format_question(n, q, with_answer))
    return "\n".join(out) + "\n"
