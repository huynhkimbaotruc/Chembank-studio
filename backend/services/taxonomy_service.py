"""Nghiệp vụ cây phân loại 5 cấp.

Cây nhỏ (vài trăm nút) nên các hàm thường nạp toàn bộ nút vào bộ nhớ một lần
rồi xử lý bằng Python — đơn giản và đủ nhanh.
"""
from __future__ import annotations

import re
from collections import defaultdict
from typing import Optional

from fastapi import HTTPException
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from backend.config import MAX_TAXONOMY_DEPTH
from backend.models import Question, TaxonomyNode
from backend.schemas import NodeCreate, NodeUpdate, ReorderIn

CODE_RE = re.compile(r"^[A-Z0-9]{1,16}$")

NodeMap = dict[int, TaxonomyNode]


# ---------------------------------------------------------------- helpers
def normalize_code(code: str) -> str:
    c = (code or "").strip().upper()
    if not CODE_RE.match(c):
        raise HTTPException(422, "Mã viết tắt chỉ gồm chữ in hoa A-Z và số 0-9 (tối đa 16 ký tự).")
    return c


def load_nodes(db: Session) -> NodeMap:
    return {n.id: n for n in db.scalars(select(TaxonomyNode)).all()}


def children_map(nodes: NodeMap) -> dict[Optional[int], list[TaxonomyNode]]:
    cmap: dict[Optional[int], list[TaxonomyNode]] = defaultdict(list)
    for n in nodes.values():
        cmap[n.parent_id].append(n)
    for lst in cmap.values():
        lst.sort(key=lambda x: (x.sort_order, x.id))
    return cmap


def path_of(node_id: int, nodes: NodeMap) -> list[TaxonomyNode]:
    path: list[TaxonomyNode] = []
    cur = nodes.get(node_id)
    guard = 0
    while cur is not None and guard < 50:
        path.append(cur)
        cur = nodes.get(cur.parent_id) if cur.parent_id is not None else None
        guard += 1
    return list(reversed(path))


def prefix_of(node_id: int, nodes: NodeMap) -> str:
    return "-".join(n.code for n in path_of(node_id, nodes))


def effective_kind(node_id: int, nodes: NodeMap) -> Optional[str]:
    """Phân loại LT/BT của nút hoặc tổ tiên gần nhất."""
    for n in reversed(path_of(node_id, nodes)):
        if n.kind:
            return n.kind
    return None


def descendant_ids(node_id: int, nodes: NodeMap) -> set[int]:
    cmap = children_map(nodes)
    result: set[int] = set()
    stack = [node_id]
    while stack:
        cur = stack.pop()
        for child in cmap.get(cur, []):
            if child.id not in result:
                result.add(child.id)
                stack.append(child.id)
    return result


def subtree_ids(node_id: int, nodes: NodeMap) -> set[int]:
    return descendant_ids(node_id, nodes) | {node_id}


def _get_or_404(nodes: NodeMap, node_id: int) -> TaxonomyNode:
    node = nodes.get(node_id)
    if node is None:
        raise HTTPException(404, "Không tìm thấy nút phân loại.")
    return node


# ---------------------------------------------------------------- queries
def build_tree(db: Session) -> dict:
    nodes = load_nodes(db)
    direct = dict(
        db.execute(select(Question.node_id, func.count()).group_by(Question.node_id)).all()
    )
    cmap = children_map(nodes)

    def build(n: TaxonomyNode, prefix: str) -> dict:
        code_path = f"{prefix}-{n.code}" if prefix else n.code
        kids = [build(c, code_path) for c in cmap.get(n.id, [])]
        return {
            "id": n.id,
            "parent_id": n.parent_id,
            "level": n.level,
            "name": n.name,
            "code": n.code,
            "kind": n.kind,
            "sort_order": n.sort_order,
            "question_count": direct.get(n.id, 0) + sum(k["question_count"] for k in kids),
            "path_code": code_path,
            "children": kids,
        }

    total = db.scalar(select(func.count()).select_from(Question)) or 0
    return {"total_questions": total, "nodes": [build(r, "") for r in cmap.get(None, [])]}


# ---------------------------------------------------------------- commands
def create_node(db: Session, data: NodeCreate) -> TaxonomyNode:
    nodes = load_nodes(db)
    level = 1
    if data.parent_id is not None:
        parent = _get_or_404(nodes, data.parent_id)
        if parent.level >= MAX_TAXONOMY_DEPTH:
            raise HTTPException(400, f"Cây phân loại tối đa {MAX_TAXONOMY_DEPTH} cấp.")
        level = parent.level + 1

    code = normalize_code(data.code)
    siblings = [n for n in nodes.values() if n.parent_id == data.parent_id]
    if any(s.code == code for s in siblings):
        raise HTTPException(409, f"Mã '{code}' đã tồn tại ở cùng cấp.")

    node = TaxonomyNode(
        parent_id=data.parent_id,
        level=level,
        name=data.name.strip(),
        code=code,
        kind=data.kind,
        sort_order=max((s.sort_order for s in siblings), default=-1) + 1,
    )
    db.add(node)
    db.commit()
    db.refresh(node)
    return node


def update_node(db: Session, node_id: int, data: NodeUpdate) -> TaxonomyNode:
    nodes = load_nodes(db)
    node = _get_or_404(nodes, node_id)

    # Ghi nhớ Smart ID "dạng tự động" trước khi đổi mã
    affected: list[tuple[Question, str]] = []
    if data.update_smart_ids:
        qs = db.scalars(
            select(Question).where(Question.node_id.in_(subtree_ids(node_id, nodes)))
        ).all()
        affected = [(q, prefix_of(q.node_id, nodes)) for q in qs]

    if data.name is not None:
        node.name = data.name.strip()
    if data.code is not None:
        code = normalize_code(data.code)
        if any(n.code == code and n.parent_id == node.parent_id and n.id != node.id for n in nodes.values()):
            raise HTTPException(409, f"Mã '{code}' đã tồn tại ở cùng cấp.")
        node.code = code
    if "kind" in data.model_fields_set:
        node.kind = data.kind

    if affected:
        new_ids: dict[int, str] = {}
        for q, old_prefix in affected:
            if q.smart_id == f"{old_prefix}-{q.seq:04d}":
                new_ids[q.id] = f"{prefix_of(q.node_id, nodes)}-{q.seq:04d}"
        targets = list(new_ids.values())
        if len(set(targets)) != len(targets):
            db.rollback()
            raise HTTPException(409, "Đổi mã sẽ tạo ra Smart ID trùng nhau.")
        with db.no_autoflush:
            clash = db.scalars(
                select(Question.smart_id).where(
                    Question.smart_id.in_(targets), Question.id.not_in(list(new_ids))
                )
            ).first()
        if clash:
            db.rollback()
            raise HTTPException(409, f"Smart ID '{clash}' đã được dùng bởi câu hỏi khác.")
        # Đổi 2 pha để tránh vi phạm UNIQUE tạm thời
        for q, _ in affected:
            if q.id in new_ids:
                q.smart_id = f"__TMP__{q.id}"
        db.flush()
        for q, _ in affected:
            if q.id in new_ids:
                q.smart_id = new_ids[q.id]

    db.commit()
    db.refresh(node)
    return node


def delete_node(db: Session, node_id: int, force: bool = False) -> dict:
    nodes = load_nodes(db)
    node = _get_or_404(nodes, node_id)
    ids = subtree_ids(node_id, nodes)
    count = db.scalar(select(func.count()).select_from(Question).where(Question.node_id.in_(ids))) or 0
    if count and not force:
        raise HTTPException(
            409,
            {"message": f"Nhánh đang chứa {count} câu hỏi. Xác nhận để xóa cả câu hỏi.", "question_count": count},
        )
    if count:
        db.execute(delete(Question).where(Question.node_id.in_(ids)))
    db.delete(node)
    db.commit()
    return {"deleted_nodes": len(ids), "deleted_questions": count}


def node_by_path_code(nodes: NodeMap, path_code: str) -> Optional[TaxonomyNode]:
    target = (path_code or "").strip().upper()
    if not target:
        return None
    for n in nodes.values():
        if prefix_of(n.id, nodes) == target:
            return n
    return None


def _next_code(prefix: str, siblings: list[TaxonomyNode]) -> str:
    nums = [int(s.code[len(prefix):]) for s in siblings if s.code.startswith(prefix) and s.code[len(prefix):].isdigit()]
    return f"{prefix}{(max(nums) if nums else 0) + 1:02d}"


KIND_NAMES = {"LT": "Lý thuyết", "BT": "Bài tập"}


def ensure_child(db: Session, nodes: NodeMap, parent: TaxonomyNode, *,
                 name: Optional[str] = None, kind: Optional[str] = None) -> TaxonomyNode:
    """Tìm nút con theo phân loại (kind) hoặc theo tên; chưa có thì tạo mới (không commit)."""
    siblings = [n for n in nodes.values() if n.parent_id == parent.id]
    if kind:
        match = next((c for c in siblings if c.kind == kind), None)
        code, label = kind, KIND_NAMES[kind]
    else:
        key = (name or "").strip().lower()
        match = next((c for c in siblings if c.name.strip().lower() == key), None)
        code, label = _next_code("D", siblings), (name or "").strip()
    if match:
        return match
    if parent.level >= MAX_TAXONOMY_DEPTH:
        raise HTTPException(400, f"Nhánh '{parent.name}' đã ở cấp tối đa, không tạo thêm nhánh con được.")
    node = TaxonomyNode(
        parent_id=parent.id, level=parent.level + 1, name=label, code=code, kind=kind,
        sort_order=max((s.sort_order for s in siblings), default=-1) + 1,
    )
    db.add(node)
    db.flush()
    nodes[node.id] = node
    return node


def resolve_import_target(db: Session, nodes: NodeMap, node_id: int,
                          form_name: Optional[str], category: str) -> TaxonomyNode:
    """Xác định nút lá để gắn câu hỏi import.

    - Nút đã là LT/BT -> dùng luôn.
    - Có tên Dạng và nút chưa phải cấp Dạng -> tìm/tạo Dạng con theo tên.
    - Ở cấp Dạng (có con LT/BT, vừa tạo Dạng, hoặc cấp 4) -> tìm/tạo con LT/BT theo phân loại câu.
    """
    node = _get_or_404(nodes, node_id)
    if node.kind:
        return node
    kids = [n for n in nodes.values() if n.parent_id == node.id]
    is_form_level = any(k.kind for k in kids) or node.level == MAX_TAXONOMY_DEPTH - 1
    if form_name and form_name.strip() and not is_form_level:
        node = ensure_child(db, nodes, node, name=form_name)
        is_form_level = True
    if is_form_level and node.level < MAX_TAXONOMY_DEPTH:
        node = ensure_child(db, nodes, node, kind=category)
    return node


def reorder(db: Session, data: ReorderIn) -> None:
    nodes = load_nodes(db)
    for idx, nid in enumerate(data.ordered_ids):
        node = _get_or_404(nodes, nid)
        if node.parent_id != data.parent_id:
            raise HTTPException(400, "Chỉ sắp xếp được các nút cùng cha.")
        node.sort_order = idx
    db.commit()
