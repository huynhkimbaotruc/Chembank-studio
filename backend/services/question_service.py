"""Nghiệp vụ câu hỏi: tìm kiếm/lọc, CRUD, bốc câu hỏi theo danh sách Smart ID."""
from __future__ import annotations

from typing import Iterable, Optional

from fastapi import HTTPException
from sqlalchemy import Select, and_, func, literal_column, select, table
from sqlalchemy.orm import Session

from backend import migrations
from backend.config import SHORT_ANSWER_MAX_LEN
from backend.models import Exam, ExamQuestion, Question
from backend.parsers import looks_like_smart_id, parse_id_list
from backend.schemas import QuestionCreate, QuestionUpdate
from backend.services import image_service as img_svc
from backend.services import smart_id_service as sid_svc
from backend.services.taxonomy_service import (
    NodeMap,
    effective_kind,
    load_nodes,
    path_of,
    subtree_ids,
)


# ---------------------------------------------------------------- serialization
def usage_counts(db: Session, question_ids: Iterable[int]) -> dict[int, int]:
    ids = list(question_ids)
    if not ids:
        return {}
    rows = db.execute(
        select(ExamQuestion.question_id, func.count(func.distinct(ExamQuestion.exam_id)))
        .where(ExamQuestion.question_id.in_(ids))
        .group_by(ExamQuestion.question_id)
    ).all()
    return {qid: cnt for qid, cnt in rows}


def to_out(q: Question, nodes: NodeMap, usage: dict[int, int]) -> dict:
    path = path_of(q.node_id, nodes)
    return {
        "id": q.id,
        "smart_id": q.smart_id,
        "seq": q.seq,
        "node_id": q.node_id,
        "node_path": [n.name for n in path],
        "node_path_code": "-".join(n.code for n in path),
        "qtype": q.qtype,
        "level": q.level,
        "category": q.category,
        "content": q.content,
        "options": q.options or [],
        "answer": q.answer or "",
        "solution": q.solution or "",
        "images": q.images or [],
        "tags": q.tags or "",
        "source": q.source or "",
        "usage_count": usage.get(q.id, 0),
        "created_at": q.created_at,
        "updated_at": q.updated_at,
    }


def serialize_many(db: Session, questions: list[Question], nodes: Optional[NodeMap] = None) -> list[dict]:
    nodes = nodes if nodes is not None else load_nodes(db)
    usage = usage_counts(db, (q.id for q in questions))
    return [to_out(q, nodes, usage) for q in questions]


# ---------------------------------------------------------------- search
def _apply_text_query(stmt: Select, q: str) -> Select:
    tokens = parse_id_list(q)
    # 1) Dán nhiều Smart ID => lọc đúng các ID đó
    if len(tokens) > 1 and all(looks_like_smart_id(t) for t in tokens):
        return stmt.where(Question.smart_id.in_(tokens))
    # 2) Một token dạng ID => tìm theo tiền tố ID
    if len(tokens) == 1 and looks_like_smart_id(tokens[0]):
        return stmt.where(Question.smart_id.startswith(tokens[0], autoescape=True))
    # 3) Từ khóa / LaTeX: mọi từ đều phải xuất hiện trong search_text
    #    (= lower Unicode của smart_id, nội dung, phương án, lời giải, tags — tính sẵn khi lưu).
    #    Các từ ≥ 3 ký tự gộp thành MỘT truy vấn FTS5 trigram ("a" "b" = chuỗi con a VÀ b, không phân
    #    biệt hoa thường) — nhanh hơn nhiều so với LIKE từng từ; từ ngắn hơn thì quét cột search_text.
    conds = []
    phrases = []
    for word in q.split():
        w = word.lower()
        if migrations.FTS_READY and len(w) >= 3:
            phrases.append('"' + w.replace('"', '""') + '"')
        else:
            conds.append(Question.search_text.contains(w, autoescape=True))
    if phrases:
        hits = select(literal_column("rowid")).select_from(table(migrations.FTS_TABLE)).where(
            literal_column(migrations.FTS_TABLE).op("MATCH")(" ".join(phrases))
        )
        conds.append(Question.id.in_(hits))
    return stmt.where(and_(*conds)) if conds else stmt


def list_questions(
    db: Session,
    *,
    q: str = "",
    node_id: Optional[int] = None,
    levels: list[str] | None = None,
    qtypes: list[str] | None = None,
    categories: list[str] | None = None,
    usage: Optional[str] = None,
    sort: str = "smart_id",
    page: int = 1,
    page_size: int = 50,
) -> dict:
    nodes = load_nodes(db)
    stmt = select(Question)

    if node_id is not None:
        if node_id not in nodes:
            raise HTTPException(404, "Không tìm thấy nút phân loại.")
        stmt = stmt.where(Question.node_id.in_(subtree_ids(node_id, nodes)))
    if q and q.strip():
        stmt = _apply_text_query(stmt, q.strip())
    if levels:
        stmt = stmt.where(Question.level.in_(levels))
    if qtypes:
        stmt = stmt.where(Question.qtype.in_(qtypes))
    if categories:
        stmt = stmt.where(Question.category.in_(categories))
    used_sub = select(ExamQuestion.question_id)
    if usage == "used":
        stmt = stmt.where(Question.id.in_(used_sub))
    elif usage == "unused":
        stmt = stmt.where(Question.id.not_in(used_sub))

    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0

    if sort == "newest":
        stmt = stmt.order_by(Question.created_at.desc(), Question.id.desc())
    elif sort == "usage":
        usage_sq = (
            select(ExamQuestion.question_id, func.count().label("cnt"))
            .group_by(ExamQuestion.question_id)
            .subquery()
        )
        stmt = stmt.outerjoin(usage_sq, usage_sq.c.question_id == Question.id).order_by(
            func.coalesce(usage_sq.c.cnt, 0).desc(), Question.smart_id
        )
    else:
        stmt = stmt.order_by(Question.smart_id)

    page = max(page, 1)
    page_size = min(max(page_size, 1), 200)
    rows = db.scalars(stmt.offset((page - 1) * page_size).limit(page_size)).all()
    return {
        "items": serialize_many(db, list(rows), nodes),
        "total": total,
        "page": page,
        "page_size": page_size,
    }


def get_detail(db: Session, question_id: int) -> dict:
    q = db.get(Question, question_id)
    if q is None:
        raise HTTPException(404, "Không tìm thấy câu hỏi.")
    out = serialize_many(db, [q])[0]
    history = db.execute(
        select(Exam.id, Exam.title, Exam.created_at)
        .join(ExamQuestion, ExamQuestion.exam_id == Exam.id)
        .where(ExamQuestion.question_id == question_id)
        .group_by(Exam.id)
        .order_by(Exam.created_at.desc(), Exam.id.desc())
    ).all()
    out["usage_history"] = [
        {"exam_id": eid, "title": title, "created_at": created} for eid, title, created in history
    ]
    return out


# ---------------------------------------------------------------- commands
def _resolve_category(nodes: NodeMap, node_id: int, requested: Optional[str]) -> str:
    return effective_kind(node_id, nodes) or requested or "LT"


def _apply_fields(q: Question, data: QuestionCreate | QuestionUpdate, category: str) -> None:
    q.node_id = data.node_id
    q.qtype = data.qtype
    q.level = data.level
    q.category = category
    q.content = data.content
    q.options = [o.model_dump(exclude_none=True) for o in data.options]
    q.answer = data.answer.strip()
    q.solution = data.solution
    q.images = list(data.images)
    q.tags = data.tags.strip()
    q.source = data.source.strip()


def validate_payload(data: QuestionCreate | QuestionUpdate) -> None:
    """Kiểm tra theo chuẩn từng dạng thức."""
    if data.qtype == "MCQ":
        labels = [o.label.upper() for o in data.options]
        if len(labels) < 2:
            raise HTTPException(422, "Câu nhiều lựa chọn cần ít nhất 2 phương án.")
        if data.answer.strip().upper() not in labels:
            raise HTTPException(422, "Đáp án đúng phải là một trong các phương án (A, B, C, D).")
    elif data.qtype == "TF":
        if len(data.options) != 4:
            raise HTTPException(422, "Câu Đúng/Sai cần đúng 4 mệnh đề a, b, c, d.")
    elif data.qtype == "SHORT":
        ans = data.answer.strip()
        if not ans:
            raise HTTPException(422, "Câu trả lời ngắn cần có đáp số.")
        if len(ans) > SHORT_ANSWER_MAX_LEN:
            raise HTTPException(422, f"Đáp số trả lời ngắn tối đa {SHORT_ANSWER_MAX_LEN} ký tự (chuẩn THPT), hiện là '{ans}'.")


def _attach_images(q: Question) -> dict[str, str]:
    """Đổi các ảnh tmp_* mà câu hỏi tham chiếu thành <SMARTID>_<n>; trả về mapping."""
    refs: list[str] = []
    refs += img_svc.find_refs(q.content)
    refs += img_svc.find_refs(q.solution)
    for o in q.options or []:
        refs += img_svc.find_refs(o.get("content", ""))
    refs += [x for x in (q.images or [])]
    mapping = img_svc.plan_rename(q.smart_id, refs)
    if not mapping:
        return {}
    q.content = img_svc.replace_refs(q.content, mapping)
    q.solution = img_svc.replace_refs(q.solution, mapping)
    q.options = [{**o, "content": img_svc.replace_refs(o.get("content", ""), mapping)} for o in q.options or []]
    q.images = [mapping.get(x, x) for x in q.images or []]
    img_svc.copy_planned(mapping)
    return mapping


def _commit_with_images(db: Session, q: Question) -> None:
    mapping = _attach_images(q)
    try:
        db.commit()
    except Exception:
        db.rollback()
        img_svc.remove_files(mapping.values())
        raise
    img_svc.remove_files(mapping.keys())


def create_question(db: Session, data: QuestionCreate) -> dict:
    validate_payload(data)
    nodes = load_nodes(db)
    if data.node_id not in nodes:
        raise HTTPException(404, "Không tìm thấy nút phân loại.")
    if data.smart_id and data.smart_id.strip():
        smart_id, seq = sid_svc.validate_custom_id(db, data.smart_id)
    else:
        _, seq, smart_id = sid_svc.next_smart_id(db, data.node_id, nodes)

    q = Question(smart_id=smart_id, seq=seq)
    _apply_fields(q, data, _resolve_category(nodes, data.node_id, data.category))
    db.add(q)
    db.flush()
    _commit_with_images(db, q)
    db.refresh(q)
    return get_detail(db, q.id)


def update_question(db: Session, question_id: int, data: QuestionUpdate) -> dict:
    q = db.get(Question, question_id)
    if q is None:
        raise HTTPException(404, "Không tìm thấy câu hỏi.")
    validate_payload(data)
    nodes = load_nodes(db)
    if data.node_id not in nodes:
        raise HTTPException(404, "Không tìm thấy nút phân loại.")

    node_changed = q.node_id != data.node_id
    if data.smart_id and data.smart_id.strip() and data.smart_id.strip().upper() != q.smart_id:
        q.smart_id, q.seq = sid_svc.validate_custom_id(db, data.smart_id, exclude_question_id=q.id)
    elif node_changed:
        _, seq, smart_id = sid_svc.next_smart_id(db, data.node_id, nodes)
        q.smart_id, q.seq = smart_id, seq

    _apply_fields(q, data, _resolve_category(nodes, data.node_id, data.category))
    _commit_with_images(db, q)
    return get_detail(db, q.id)


def delete_question(db: Session, question_id: int) -> None:
    q = db.get(Question, question_id)
    if q is None:
        raise HTTPException(404, "Không tìm thấy câu hỏi.")
    db.delete(q)
    db.commit()


def resolve_ids(db: Session, text: str) -> dict:
    tokens = parse_id_list(text)
    if not tokens:
        return {"found": [], "missing": []}
    rows = db.scalars(select(Question).where(Question.smart_id.in_(tokens))).all()
    by_id = {q.smart_id: q for q in rows}
    ordered = [by_id[t] for t in tokens if t in by_id]
    return {
        "found": serialize_many(db, ordered),
        "missing": [t for t in tokens if t not in by_id],
    }
