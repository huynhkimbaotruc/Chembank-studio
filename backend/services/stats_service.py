"""GĐ5: số liệu cho bảng thống kê sức khỏe hệ thống."""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.config import ARCHIVES_DIR, BACKUPS_DIR, DB_PATH, IMAGES_DIR, TMP_IMAGE_PREFIX, TRASH_DIR
from backend.models import Exam, ExamQuestion, ExamVariant, Question, TaxonomyNode
from backend.services.maintenance_service import db_index_info, dir_size
from backend.services.taxonomy_service import children_map, load_nodes

LEVELS = ["NB", "TH", "VD", "VDC"]
QTYPES = ["MCQ", "TF", "SHORT", "ESSAY"]


def school_year_of(dt: datetime | None) -> str | None:
    """Năm học tính từ 1/9: 15/10/2025 -> '2025-2026', 3/5/2026 -> '2025-2026'."""
    if dt is None:
        return None
    start = dt.year if dt.month >= 9 else dt.year - 1
    return f"{start}-{start + 1}"


def school_year_range(label: str) -> tuple[datetime, datetime]:
    start = int(label.split("-")[0])
    return datetime(start, 9, 1), datetime(start + 1, 9, 1)


def get_stats(db: Session) -> dict:
    nodes = load_nodes(db)
    cmap = children_map(nodes)

    # Đếm theo nút + thuộc tính, rồi cộng dồn lên tổ tiên
    rows = db.execute(
        select(Question.node_id, Question.level, Question.qtype, Question.category, func.count())
        .group_by(Question.node_id, Question.level, Question.qtype, Question.category)
    ).all()
    per_node: Counter[int] = Counter()
    by_level: Counter[str] = Counter()
    by_qtype: Counter[str] = Counter()
    by_cat: Counter[str] = Counter()
    level_cat: dict[str, Counter[str]] = defaultdict(Counter)
    for node_id, level, qtype, cat, n in rows:
        per_node[node_id] += n
        by_level[level] += n
        by_qtype[qtype] += n
        by_cat[cat] += n
        level_cat[level][cat] += n

    def subtotal(nid: int) -> int:
        return per_node.get(nid, 0) + sum(subtotal(c.id) for c in cmap.get(nid, []))

    grades = []
    for g in cmap.get(None, []):
        chapters = [
            {"id": c.id, "name": c.name, "code": c.code, "count": subtotal(c.id)} for c in cmap.get(g.id, [])
        ]
        grades.append({"id": g.id, "name": g.name, "code": g.code, "count": subtotal(g.id), "chapters": chapters})

    total = sum(per_node.values())

    # Tần suất sử dụng = số đề gốc khác nhau chứa câu
    usage_rows = db.execute(
        select(ExamQuestion.question_id, func.count(func.distinct(ExamQuestion.exam_id))).group_by(ExamQuestion.question_id)
    ).all()
    usage = Counter()
    for _qid, cnt in usage_rows:
        usage["1" if cnt == 1 else "2-3" if cnt <= 3 else "4+"] += 1
    used = len(usage_rows)
    top_ids = sorted(usage_rows, key=lambda r: -r[1])[:10]
    sid = dict(db.execute(select(Question.id, Question.smart_id).where(Question.id.in_([r[0] for r in top_ids]))).all())
    top_used = [{"smart_id": sid.get(qid, "?"), "count": cnt} for qid, cnt in top_ids]

    # Năm học & tăng trưởng theo tháng (12 tháng gần nhất có dữ liệu)
    created = db.execute(select(Question.created_at)).scalars().all()
    years: Counter[str] = Counter(y for y in (school_year_of(d) for d in created) if y)
    months: Counter[str] = Counter(d.strftime("%Y-%m") for d in created if d)
    # 12 tháng liên tiếp tính đến tháng hiện tại (tháng không có câu mới = 0, không bỏ trống trục thời gian)
    now = datetime.now()
    month_keys = []
    y, m = now.year, now.month
    for _ in range(12):
        month_keys.append(f"{y:04d}-{m:02d}")
        y, m = (y, m - 1) if m > 1 else (y - 1, 12)
    month_keys.reverse()

    img_size, img_count = dir_size(IMAGES_DIR)
    tmp = [p for p in IMAGES_DIR.glob(f"{TMP_IMAGE_PREFIX}*") if p.is_file()]
    trash_size, trash_count = dir_size(TRASH_DIR)
    arc_size, arc_count = dir_size(ARCHIVES_DIR)
    bk_size, bk_count = dir_size(BACKUPS_DIR)
    journal = DB_PATH.with_name(DB_PATH.name + "-journal")

    return {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "totals": {
            "questions": total,
            "exams": db.scalar(select(func.count()).select_from(Exam)) or 0,
            "variants": db.scalar(select(func.count()).select_from(ExamVariant)) or 0,
            "nodes": db.scalar(select(func.count()).select_from(TaxonomyNode)) or 0,
            "ai_questions": db.scalar(select(func.count()).select_from(Question).where(Question.tags == "AI")) or 0,
        },
        "grades": grades,
        "by_level": [{"key": k, "count": by_level.get(k, 0)} for k in LEVELS],
        "by_qtype": [{"key": k, "count": by_qtype.get(k, 0)} for k in QTYPES],
        "by_category": [{"key": k, "count": by_cat.get(k, 0)} for k in ("LT", "BT")],
        "level_category": [{"level": k, "LT": level_cat[k].get("LT", 0), "BT": level_cat[k].get("BT", 0)} for k in LEVELS],
        "usage": {
            "unused": total - used,
            "once": usage.get("1", 0),
            "two_three": usage.get("2-3", 0),
            "four_plus": usage.get("4+", 0),
            "top": top_used,
        },
        "school_years": [{"year": y, "count": years[y]} for y in sorted(years, reverse=True)],
        "monthly": [{"month": k, "count": months.get(k, 0)} for k in month_keys],
        "storage": {
            "db_size": DB_PATH.stat().st_size if DB_PATH.exists() else 0,
            "journal_present": journal.exists(),
            "images_size": img_size,
            "images_count": img_count,
            "tmp_count": len(tmp),
            "tmp_size": sum(p.stat().st_size for p in tmp),
            "trash_size": trash_size,
            "trash_count": trash_count,
            "archives_size": arc_size,
            "archives_count": arc_count,
            "backups_size": bk_size,
            "backups_count": bk_count,
        },
        "db": db_index_info(),
    }
