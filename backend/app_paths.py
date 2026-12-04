"""Đường dẫn theo hệ điều hành + file cấu hình `app_config.json` (chuẩn bị đóng gói Desktop).

Không import module nào khác của backend (config.py và launcher đều dùng file này).

Thứ tự chọn THƯ MỤC DỮ LIỆU (chứa chembank.db, images/, exports/, ...):
  1. Biến môi trường CHEMBANK_DATA_DIR (kiểm thử / người dùng nâng cao).
  2. `data_dir` trong app_config.json (người dùng chọn ở hộp thoại lần đầu hoặc trang Cài đặt hệ thống).
     Nếu thư mục đó KHÔNG tồn tại (ổ USB/OneDrive chưa sẵn sàng) thì KHÔNG tự tạo thư mục rỗng mà
     dùng tạm thư mục mặc định và báo cảnh báo => tránh "mất" dữ liệu vì mở nhầm một kho trống.
  3. Mặc định:
     - Chế độ Desktop (bản đóng gói, hoặc chạy qua `python -m backend.desktop`): Documents/ChemBankStudio_Data
     - Chế độ mã nguồn (start_windows.bat / start_mac.command): <thư mục dự án>/data (như các giai đoạn trước)

app_config.json nằm ở thư mục cấu hình của máy (không đồng bộ giữa các máy):
  Windows: %APPDATA%\\ChemBankStudio      macOS: ~/Library/Application Support/ChemBankStudio
  (đổi được bằng CHEMBANK_CONFIG_DIR khi kiểm thử).
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Any, Optional

APP_NAME = "ChemBankStudio"
DATA_FOLDER_NAME = "ChemBankStudio_Data"
CONFIG_FILE = "app_config.json"
SOURCE_ROOT = Path(__file__).resolve().parent.parent


def is_frozen() -> bool:
    """True khi chạy từ bản đóng gói (PyInstaller...)."""
    return bool(getattr(sys, "frozen", False))


def is_desktop() -> bool:
    return is_frozen() or os.environ.get("CHEMBANK_DESKTOP") == "1"


def resource_dir() -> Path:
    """Nơi chứa file đi kèm ứng dụng (frontend/dist...): thư mục giải nén của bản đóng gói hoặc thư mục dự án."""
    if is_frozen():
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
    return SOURCE_ROOT


def install_dir() -> Path:
    return Path(sys.executable).resolve().parent if is_frozen() else SOURCE_ROOT


def config_dir() -> Path:
    env = os.environ.get("CHEMBANK_CONFIG_DIR")
    if env:
        return Path(env).expanduser().resolve()
    if sys.platform == "win32":
        base = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
        return Path(base) / APP_NAME
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / APP_NAME
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / APP_NAME


def config_path() -> Path:
    return config_dir() / CONFIG_FILE


def load_config() -> dict[str, Any]:
    try:
        data = json.loads(config_path().read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_config(updates: dict[str, Any]) -> dict[str, Any]:
    """Gộp `updates` vào file cấu hình (ghi nguyên tử: file tạm rồi os.replace)."""
    data = load_config()
    data.update(updates)
    d = config_dir()
    d.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix="app_config_", suffix=".tmp", dir=d)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, config_path())
    return data


def documents_dir() -> Path:
    """Thư mục Documents thật (Windows có thể đã bị OneDrive chuyển hướng => hỏi hệ điều hành)."""
    if sys.platform == "win32":
        try:
            import ctypes
            from ctypes import wintypes

            buf = ctypes.create_unicode_buffer(wintypes.MAX_PATH)
            if ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, buf) == 0 and buf.value:  # CSIDL_PERSONAL
                return Path(buf.value)
        except Exception:
            pass
    return Path.home() / "Documents"


def default_data_dir() -> Path:
    if is_desktop():
        return documents_dir() / DATA_FOLDER_NAME
    return SOURCE_ROOT / "data"


def resolve_data_dir() -> tuple[Path, str, Optional[str]]:
    """Trả về (thư mục dữ liệu, nguồn 'env'|'config'|'default', cảnh báo hoặc None)."""
    env = os.environ.get("CHEMBANK_DATA_DIR")
    if env:
        return Path(env).expanduser().resolve(), "env", None
    configured = load_config().get("data_dir")
    if isinstance(configured, str) and configured.strip():
        p = Path(configured).expanduser()
        if p.is_dir():
            return p.resolve(), "config", None
        return (default_data_dir().resolve(), "default",
                f"Không tìm thấy thư mục dữ liệu đã chọn: {p}. Ổ đĩa / OneDrive có thể chưa sẵn sàng — "
                "đang dùng tạm thư mục mặc định. Kiểm tra lại rồi khởi động lại ứng dụng.")
    return default_data_dir().resolve(), "default", None


def needs_setup() -> bool:
    """Bản Desktop mở lần đầu (chưa từng chọn thư mục dữ liệu) => giao diện hiện hộp thoại chọn."""
    return is_desktop() and not os.environ.get("CHEMBANK_DATA_DIR") and "data_dir" not in load_config()
