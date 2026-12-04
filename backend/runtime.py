"""Trạng thái tiến trình đang chạy (do backend/desktop.py thiết lập khi chạy bản Desktop).

`restart_hook` != None nghĩa là tiến trình được launcher quản lý: gọi hook => máy chủ dừng êm
(đóng kết nối, xong request đang chạy) rồi launcher khởi động lại tiến trình mới trên CÙNG cổng.
"""
from __future__ import annotations

import os
from typing import Callable, Optional

restart_hook: Optional[Callable[[], None]] = None
shutdown_hook: Optional[Callable[[], None]] = None


def port() -> Optional[int]:
    try:
        return int(os.environ["CHEMBANK_PORT"])
    except (KeyError, ValueError):
        return None
