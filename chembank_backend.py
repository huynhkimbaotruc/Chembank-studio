"""Điểm vào của máy chủ ChemBank khi đóng gói bằng PyInstaller (chembank_backend.exe / chembank_backend).

Vỏ Electron (desktop/) chạy:  chembank_backend --port <cổng> --parent-pid <pid Electron>
  - phục vụ API + giao diện (frontend/dist được gói kèm) tại http://127.0.0.1:<cổng>/
  - thoát mã 3 khi giao diện yêu cầu khởi động lại (đổi thư mục dữ liệu) => Electron chạy lại
  - thoát mã 0 khi POST /api/system/shutdown, hoặc khi tiến trình cha không còn
Không có cửa sổ console (PyInstaller console=False): log ghi vào <thư mục cấu hình>/logs/chembank.log.

Chạy thử từ mã nguồn:  python chembank_backend.py --port 8000
"""
import multiprocessing
import sys

if __name__ == "__main__":
    multiprocessing.freeze_support()
    from backend.desktop import main

    main(["--serve", *sys.argv[1:]])
