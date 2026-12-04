"""Migration nhẹ cho SQLite + chỉ mục tăng tốc.

`Base.metadata.create_all` chỉ tạo BẢNG mới (VD `exam_variants`), không thêm CỘT vào bảng đã có
và không tạo chỉ mục cho bảng đã tồn tại. Mọi bước dưới đây kiểm tra trước nên chạy lại nhiều lần vẫn an toàn.

`prepare_database()` được gọi khi khởi động và sau khi khôi phục bản sao lưu.
"""
from __future__ import annotations

import logging

from sqlalchemy import text
from sqlalchemy.engine import Engine

log = logging.getLogger("chembank")

# (bảng, cột, kiểu SQL) — thêm vào cuối danh sách khi nâng cấp schema
COLUMNS: list[tuple[str, str, str]] = [
    ("exams", "settings", "JSON"),  # Giai đoạn 3
    ("questions", "search_text", "TEXT NOT NULL DEFAULT ''"),  # Giai đoạn 5
]

# (tên, bảng, cột) — chỉ mục phụ (GĐ5). smart_id (UNIQUE) và node_id đã có chỉ mục từ create_all.
INDEXES: list[tuple[str, str, str]] = [
    ("ix_q_node_cat_level_qtype", "questions", "node_id, category, level, qtype"),
    ("ix_q_cat_level_qtype", "questions", "category, level, qtype"),
    ("ix_q_qtype", "questions", "qtype"),
    ("ix_q_level", "questions", "level"),
    ("ix_q_created", "questions", "created_at"),
    ("ix_eq_question", "exam_questions", "question_id, exam_id"),
    ("ix_eq_exam", "exam_questions", "exam_id, position"),
    ("ix_tax_parent", "taxonomy_nodes", "parent_id, sort_order"),
]

FTS_TABLE = "questions_fts"
# Bảng FTS5 dạng "external content" trỏ vào questions.search_text; trigram => LIKE '%từ%' dùng được chỉ mục
FTS_SQL = [
    f"CREATE VIRTUAL TABLE IF NOT EXISTS {FTS_TABLE} USING fts5("
    "search_text, content='questions', content_rowid='id', tokenize='trigram')",
    f"CREATE TRIGGER IF NOT EXISTS questions_fts_ai AFTER INSERT ON questions BEGIN "
    f"INSERT INTO {FTS_TABLE}(rowid, search_text) VALUES (new.id, new.search_text); END",
    f"CREATE TRIGGER IF NOT EXISTS questions_fts_ad AFTER DELETE ON questions BEGIN "
    f"INSERT INTO {FTS_TABLE}({FTS_TABLE}, rowid, search_text) VALUES ('delete', old.id, old.search_text); END",
    f"CREATE TRIGGER IF NOT EXISTS questions_fts_au AFTER UPDATE OF search_text ON questions BEGIN "
    f"INSERT INTO {FTS_TABLE}({FTS_TABLE}, rowid, search_text) VALUES ('delete', old.id, old.search_text); "
    f"INSERT INTO {FTS_TABLE}(rowid, search_text) VALUES (new.id, new.search_text); END",
]

# True khi bảng FTS5 sẵn sàng (question_service dùng để chọn cách tìm kiếm)
FTS_READY = False


def run_migrations(engine: Engine) -> list[str]:
    applied: list[str] = []
    with engine.begin() as conn:
        for table, column, sql_type in COLUMNS:
            cols = {row[1] for row in conn.execute(text(f"PRAGMA table_info({table})"))}
            if cols and column not in cols:
                conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {sql_type}"))
                applied.append(f"{table}.{column}")
    return applied


def ensure_indexes(engine: Engine) -> list[str]:
    created: list[str] = []
    with engine.begin() as conn:
        existing = {r[0] for r in conn.execute(text("SELECT name FROM sqlite_master WHERE type='index'"))}
        for name, table, cols in INDEXES:
            if name not in existing:
                conn.execute(text(f"CREATE INDEX IF NOT EXISTS {name} ON {table} ({cols})"))
                created.append(name)
    return created


def backfill_search_text(engine: Engine, only_empty: bool = True) -> int:
    """Tính search_text cho câu hỏi cũ (hoặc toàn bộ). Trả về số dòng đã cập nhật."""
    from backend.database import SessionLocal
    from backend.models import Question
    from backend.models.question import build_search_text
    from sqlalchemy import select, update

    changed = 0
    with SessionLocal() as db:
        stmt = select(Question)
        if only_empty:
            stmt = stmt.where(Question.search_text == "")
        rows = db.scalars(stmt).all()
        updates = []
        for q in rows:
            st = build_search_text(q)
            if st != q.search_text:
                updates.append({"qid": q.id, "st": st})
        # UPDATE thuần (không qua ORM) để không đổi updated_at
        for chunk in range(0, len(updates), 500):
            for u in updates[chunk : chunk + 500]:
                db.execute(update(Question).where(Question.id == u["qid"]).values(search_text=u["st"],
                                                                                    updated_at=Question.updated_at))
            db.commit()
        changed = len(updates)
    return changed


def ensure_search_index(engine: Engine, rebuild: bool = False) -> bool:
    """Tạo bảng FTS5 + trigger nếu SQLite hỗ trợ. Trả về FTS_READY."""
    global FTS_READY
    try:
        with engine.begin() as conn:
            existed = conn.execute(
                text("SELECT 1 FROM sqlite_master WHERE type='table' AND name=:n"), {"n": FTS_TABLE}
            ).first() is not None
            for sql in FTS_SQL:
                conn.execute(text(sql))
            if rebuild or not existed:
                conn.execute(text(f"INSERT INTO {FTS_TABLE}({FTS_TABLE}) VALUES ('rebuild')"))
        FTS_READY = True
    except Exception as e:  # SQLite không có FTS5 => vẫn tìm kiếm được bằng LIKE trên search_text
        log.warning("Không tạo được chỉ mục FTS5 (%s) — dùng tìm kiếm thường.", e)
        FTS_READY = False
    return FTS_READY


def prepare_database(engine: Engine) -> list[str]:
    """create_all + thêm cột + chỉ mục + search_text + FTS. Dùng khi khởi động và sau khi khôi phục."""
    from backend import models  # noqa: F401  (đăng ký bảng)
    from backend.database import Base

    Base.metadata.create_all(bind=engine)
    applied = run_migrations(engine)
    applied += [f"index {n}" for n in ensure_indexes(engine)]
    filled = backfill_search_text(engine)
    if filled:
        applied.append(f"search_text ({filled} câu)")
    ensure_search_index(engine, rebuild=bool(filled))
    return applied
