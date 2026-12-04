"""GĐ5: xuất kho câu hỏi ra Excel và xuất Chương/Chuyên đề thành tài liệu Word."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.exporters.book_exporter import build_book_docx
from backend.exporters.xlsx_exporter import build_xlsx
from backend.models import Question
from backend.services.question_service import usage_counts
from backend.services.taxonomy_service import children_map, load_nodes, path_of, subtree_ids


def tree_order(nodes) -> dict[int, int]:
    """Thứ tự duyệt cây theo chiều sâu (giống cây bên trái)."""
    cmap = children_map(nodes)
    order: dict[int, int] = {}
    stack = list(reversed(cmap.get(None, [])))
    while stack:
        n = stack.pop()
        order[n.id] = len(order)
        stack.extend(reversed(cmap.get(n.id, [])))
    return order


def _sorted(questions: list[Question], order: dict[int, int]) -> list[Question]:
    return sorted(questions, key=lambda q: (order.get(q.node_id, 0), q.seq, q.smart_id))


def export_xlsx(db: Session, node_ids: Optional[list[int]] = None) -> tuple[bytes, str]:
    nodes = load_nodes(db)
    stmt = select(Question)
    title = "Toàn bộ ngân hàng"
    if node_ids:
        missing = [i for i in node_ids if i not in nodes]
        if missing:
            raise HTTPException(404, f"Không tìm thấy nhánh: {missing}")
        ids: set[int] = set()
        for nid in node_ids:
            ids |= subtree_ids(nid, nodes)
        stmt = stmt.where(Question.node_id.in_(ids))
        title = ", ".join(nodes[i].name for i in node_ids)
    questions = list(db.scalars(stmt).all())
    if not questions:
        raise HTTPException(422, "Không có câu hỏi nào để xuất.")
    order = tree_order(nodes)
    questions = _sorted(questions, order)
    paths = {nid: path_of(nid, nodes) for nid in {q.node_id for q in questions}}
    usage = usage_counts(db, (q.id for q in questions))
    data = build_xlsx(questions, paths, usage, title)
    if node_ids and len(node_ids) == 1:
        suffix = "-".join(n.code for n in path_of(node_ids[0], nodes))
    else:
        suffix = "ToanBo" if not node_ids else f"{len(node_ids)}nhanh"
    return data, f"NganHang_{suffix}_{datetime.now():%Y-%m-%d}.xlsx"


def export_book(db: Session, node_id: int, with_ids: bool = True) -> tuple[bytes, str, list[str]]:
    nodes = load_nodes(db)
    root = nodes.get(node_id)
    if root is None:
        raise HTTPException(404, "Không tìm thấy nhánh.")
    questions = list(db.scalars(select(Question).where(Question.node_id.in_(subtree_ids(node_id, nodes)))).all())
    if not questions:
        raise HTTPException(422, "Nhánh này chưa có câu hỏi nào.")
    order = tree_order(nodes)
    warnings: list[str] = []
    data = build_book_docx(root, path_of(node_id, nodes), _sorted(questions, order), nodes, order, with_ids, warnings)
    code = "-".join(n.code for n in path_of(node_id, nodes))
    return data, f"ChuyenDe_{code}_{root.name}.docx", warnings
