from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base


class TaxonomyNode(Base):
    """Một nút trong cây phân loại 5 cấp.

    level: 1=Khối/Chuyên đề, 2=Chương, 3=Bài học, 4=Dạng câu hỏi, 5=Phân loại (LT/BT)
    code : mã viết tắt dùng ghép Smart ID (VD: H11, C02, B03, D01, LT)
    kind : 'LT' | 'BT' nếu nút là nút phân loại Lý thuyết/Bài tập, ngược lại None
    """

    __tablename__ = "taxonomy_nodes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    parent_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("taxonomy_nodes.id", ondelete="CASCADE"), index=True, nullable=True
    )
    level: Mapped[int] = mapped_column(Integer, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    code: Mapped[str] = mapped_column(String(32), nullable=False)
    kind: Mapped[Optional[str]] = mapped_column(String(2), nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    parent: Mapped[Optional["TaxonomyNode"]] = relationship(
        back_populates="children", remote_side="TaxonomyNode.id"
    )
    children: Mapped[list["TaxonomyNode"]] = relationship(
        back_populates="parent",
        cascade="all, delete-orphan",
        order_by="TaxonomyNode.sort_order",
    )
