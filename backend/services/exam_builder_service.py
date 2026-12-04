"""Tạo đề tự động theo ma trận và "Đổi câu tương đương".

Ma trận: mỗi dòng = (nhánh bất kỳ trong cây [bao gồm nhánh con], LT/BT, mức độ, dạng thức, số câu).
Các dòng được xử lý theo thứ tự; câu đã bốc ở dòng trước (và câu đang có trong giỏ - `exclude_ids`)
không bị bốc lại.
"""
from __future__ import annotations

import random
from typing import Iterable, Optional

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.models import ExamQuestion, Question
from backend.schemas import MatrixIn, SwapIn
from backend.services.question_service import serialize_many
from backend.services.taxonomy_service import NodeMap, load_nodes, subtree_ids


def _usage_subquery():
    return (
        select(ExamQuestion.question_id, func.count(func.distinct(ExamQuestion.exam_id)).label("cnt"))
        .group_by(ExamQuestion.question_id)
        .subquery()
    )


def _candidates(
    db: Session,
    nodes: NodeMap,
    node_id: int,
    *,
    category: Optional[str] = None,
    level: Optional[str] = None,
    qtype: Optional[str] = None,
    exclude: Iterable[int] = (),
) -> list[tuple[int, int]]:
    """[(question_id, usage_count)] khớp điều kiện."""
    if node_id not in nodes:
        raise HTTPException(404, f"Không tìm thấy nhánh id={node_id}.")
    usage = _usage_subquery()
    stmt = (
        select(Question.id, func.coalesce(usage.c.cnt, 0))
        .outerjoin(usage, usage.c.question_id == Question.id)
        .where(Question.node_id.in_(subtree_ids(node_id, nodes)))
    )
    if category:
        stmt = stmt.where(Question.category == category)
    if level:
        stmt = stmt.where(Question.level == level)
    if qtype:
        stmt = stmt.where(Question.qtype == qtype)
    excluded = set(exclude)
    return [(qid, cnt) for qid, cnt in db.execute(stmt).all() if qid not in excluded]


def _pick(cands: list[tuple[int, int]], k: int, prefer_least_used: bool, rng: random.Random) -> list[int]:
    cands = list(cands)
    rng.shuffle(cands)  # ngẫu nhiên giữa các câu có cùng số lần dùng
    if prefer_least_used:
        cands.sort(key=lambda c: c[1])  # sort ổn định => vẫn giữ thứ tự ngẫu nhiên trong cùng nhóm
    return [qid for qid, _ in cands[:k]]


def availability(db: Session, data: MatrixIn) -> list[int]:
    nodes = load_nodes(db)
    return [
        len(_candidates(db, nodes, r.node_id, category=r.category, level=r.level, qtype=r.qtype,
                        exclude=data.exclude_ids))
        for r in data.rows
    ]


def generate(db: Session, data: MatrixIn, seed: Optional[int] = None) -> dict:
    nodes = load_nodes(db)
    rng = random.Random(seed)
    taken: set[int] = set(data.exclude_ids)
    picked_all: list[int] = []
    rows_out = []
    for i, r in enumerate(data.rows):
        cands = _candidates(db, nodes, r.node_id, category=r.category, level=r.level, qtype=r.qtype, exclude=taken)
        picked = _pick(cands, r.count, data.prefer_least_used, rng) if r.count else []
        taken.update(picked)
        picked_all.extend(picked)
        rows_out.append({"index": i, "requested": r.count, "available": len(cands), "picked": len(picked)})

    by_id = {q.id: q for q in db.scalars(select(Question).where(Question.id.in_(picked_all))).all()}
    questions = [by_id[qid] for qid in picked_all if qid in by_id]
    return {"questions": serialize_many(db, questions, nodes), "rows": rows_out}


def swap(db: Session, data: SwapIn) -> dict:
    """Bốc ngẫu nhiên 1 câu khác cùng Dạng bài, cùng mức độ và dạng thức (để giữ cấu trúc các phần)."""
    q = db.get(Question, data.question_id)
    if q is None:
        raise HTTPException(404, "Không tìm thấy câu hỏi.")
    nodes = load_nodes(db)
    node = nodes.get(q.node_id)
    # Nút LT/BT -> lấy nút cha (Dạng bài) để tìm trong cả dạng
    form = nodes.get(node.parent_id) if node is not None and node.kind and node.parent_id else node
    if form is None:
        raise HTTPException(404, "Không xác định được Dạng bài của câu hỏi.")
    exclude = set(data.exclude_ids) | {q.id}
    rng = random.Random()
    for category in (q.category, None):  # ưu tiên cùng LT/BT, sau đó mới nới điều kiện
        cands = _candidates(db, nodes, form.id, category=category, level=q.level, qtype=q.qtype, exclude=exclude)
        if cands:
            if data.prefer_least_used:
                low = min(c[1] for c in cands)
                cands = [c for c in cands if c[1] == low]
            qid = rng.choice(cands)[0]
            return serialize_many(db, [db.get(Question, qid)], nodes)[0]
    raise HTTPException(
        404,
        f"Không còn câu nào khác cùng Dạng “{form.name}”, mức độ {q.level}, dạng thức {q.qtype} để đổi.",
    )
