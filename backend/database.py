"""Kết nối SQLite + cấu hình PRAGMA an toàn khi đồng bộ OneDrive.

- journal_mode=DELETE : không sinh file .wal/.shm (gây xung đột khi OneDrive đồng bộ
  giữa Windows và macOS). File `-journal` chỉ tồn tại trong lúc ghi rồi tự xóa.
- synchronous=FULL    : ghi đĩa an toàn tối đa.
- foreign_keys=ON     : bật ràng buộc khóa ngoại (ON DELETE CASCADE).
"""
from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from backend.config import DB_PATH

engine = create_engine(
    f"sqlite:///{DB_PATH.as_posix()}",
    connect_args={"check_same_thread": False},
)


def _vn_lower(value):
    """lower() hỗ trợ Unicode (SQLite lower() chỉ xử lý ASCII)."""
    return value.lower() if isinstance(value, str) else value


@event.listens_for(engine, "connect")
def _configure_sqlite(dbapi_conn, _record) -> None:
    cur = dbapi_conn.cursor()
    cur.execute("PRAGMA journal_mode=DELETE;")
    cur.execute("PRAGMA synchronous=FULL;")
    cur.execute("PRAGMA foreign_keys=ON;")
    cur.close()
    dbapi_conn.create_function("vn_lower", 1, _vn_lower, deterministic=True)


SessionLocal = sessionmaker(bind=engine, autoflush=True, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
