"""CLI: python -m backend.seed [--reset]

--reset : XÓA TOÀN BỘ dữ liệu (câu hỏi, đề thi, cây phân loại) rồi nạp lại dữ liệu mẫu.
"""
from __future__ import annotations

import sys

from backend import models  # noqa: F401
from backend.database import Base, SessionLocal, engine
from backend.seed.seed_data import seed_if_empty


def main() -> None:
    if "--reset" in sys.argv:
        answer = input("Thao tác này XÓA TOÀN BỘ dữ liệu. Gõ 'XOA' để xác nhận: ")
        if answer.strip() != "XOA":
            print("Đã hủy.")
            return
        Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seeded = seed_if_empty(db)
    print("Đã nạp dữ liệu mẫu." if seeded else "Database đã có dữ liệu — bỏ qua seed.")


if __name__ == "__main__":
    main()
