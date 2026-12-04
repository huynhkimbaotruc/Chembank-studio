"""Điểm vào của bản Desktop (dùng làm script chính khi đóng gói bằng PyInstaller).

Chạy thử từ mã nguồn:  python chembank_desktop.py   (tương đương python -m backend.desktop)
"""
import multiprocessing

from backend.desktop import main

if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()
