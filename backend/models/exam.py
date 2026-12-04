from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base


class Exam(Base):
    """Đề thi đã lưu (đề gốc). Mỗi đề làm 'số lần đã dùng' của các câu trong đề tăng 1."""

    __tablename__ = "exams"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    # Thiết lập xuất đề: header Sở/Trường, bảng nguyên tử khối, mã đề, tùy chọn trộn (GĐ3)
    settings: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    items: Mapped[list["ExamQuestion"]] = relationship(
        back_populates="exam",
        cascade="all, delete-orphan",
        order_by="ExamQuestion.position",
        passive_deletes=True,
    )
    variants: Mapped[list["ExamVariant"]] = relationship(
        back_populates="exam",
        cascade="all, delete-orphan",
        order_by="ExamVariant.id",
        passive_deletes=True,
    )


class ExamQuestion(Base):
    __tablename__ = "exam_questions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    exam_id: Mapped[int] = mapped_column(
        ForeignKey("exams.id", ondelete="CASCADE"), index=True, nullable=False
    )
    question_id: Mapped[int] = mapped_column(
        ForeignKey("questions.id", ondelete="CASCADE"), index=True, nullable=False
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    points: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    exam: Mapped[Exam] = relationship(back_populates="items")
    question = relationship("Question", back_populates="exam_links")


class ExamVariant(Base):
    """Một mã đề đã trộn từ đề gốc.

    `layout` = [{part, number, question_id, order: [nhãn gốc theo thứ tự mới], answer}]
    """

    __tablename__ = "exam_variants"
    __table_args__ = (UniqueConstraint("exam_id", "code", name="uq_exam_variant_code"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    exam_id: Mapped[int] = mapped_column(
        ForeignKey("exams.id", ondelete="CASCADE"), index=True, nullable=False
    )
    code: Mapped[str] = mapped_column(String(16), nullable=False)
    layout: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    exam: Mapped[Exam] = relationship(back_populates="variants")
