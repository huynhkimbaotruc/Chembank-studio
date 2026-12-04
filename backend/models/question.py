from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text, event, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base


class Question(Base):
    """Câu hỏi trong ngân hàng.

    qtype   : MCQ (nhiều lựa chọn) | TF (đúng/sai) | SHORT (trả lời ngắn) | ESSAY (tự luận)
    level   : NB | TH | VD | VDC
    category: LT | BT
    options : JSON list [{label, content, is_true?}]
    images  : JSON list tên file trong data/images
    """

    __tablename__ = "questions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    smart_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    seq: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    node_id: Mapped[int] = mapped_column(
        ForeignKey("taxonomy_nodes.id", ondelete="RESTRICT"), index=True, nullable=False
    )

    qtype: Mapped[str] = mapped_column(String(10), nullable=False)
    level: Mapped[str] = mapped_column(String(4), nullable=False)
    category: Mapped[str] = mapped_column(String(2), nullable=False)

    content: Mapped[str] = mapped_column(Text, nullable=False, default="")
    options: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    answer: Mapped[str] = mapped_column(Text, nullable=False, default="")
    solution: Mapped[str] = mapped_column(Text, nullable=False, default="")
    images: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    tags: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    source: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    # GĐ5: văn bản tìm kiếm đã chuẩn hóa (lower Unicode của smart_id, nội dung, phương án, lời giải, tags).
    # Tự tính lại trước mỗi INSERT/UPDATE (event bên dưới); bảng FTS5 `questions_fts` đánh chỉ mục cột này.
    search_text: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    node = relationship("TaxonomyNode")
    exam_links = relationship(
        "ExamQuestion", back_populates="question", cascade="all, delete-orphan", passive_deletes=True
    )


def build_search_text(q: Question) -> str:
    parts = [q.smart_id or "", q.content or "", q.solution or "", q.tags or ""]
    parts += [str(o.get("content", "")) for o in (q.options or []) if isinstance(o, dict)]
    return "\n".join(p for p in parts if p).lower()


@event.listens_for(Question, "before_insert")
@event.listens_for(Question, "before_update")
def _refresh_search_text(_mapper, _conn, target: Question) -> None:
    target.search_text = build_search_text(target)
