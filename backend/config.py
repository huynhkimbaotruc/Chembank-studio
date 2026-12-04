"""Cấu hình đường dẫn & hằng số toàn cục của ChemBank Studio."""
from __future__ import annotations

import os
from pathlib import Path

from backend import app_paths

APP_VERSION = "5.0.0"

ROOT_DIR = Path(__file__).resolve().parent.parent

# Thư mục dữ liệu: CHEMBANK_DATA_DIR > app_config.json > mặc định (xem app_paths.py).
# Đổi thư mục khi đang chạy => lưu app_config.json rồi KHỞI ĐỘNG LẠI tiến trình (các hằng dưới đây tính 1 lần).
DATA_DIR, DATA_DIR_SOURCE, DATA_DIR_WARNING = app_paths.resolve_data_dir()
DB_PATH = DATA_DIR / "chembank.db"
IMAGES_DIR = DATA_DIR / "images"
SAMPLES_DIR = DATA_DIR / "samples"
EXPORTS_DIR = DATA_DIR / "exports"

# Bản build React (npm run build). Bản đóng gói: nằm trong thư mục tài nguyên của gói.
FRONTEND_DIST = app_paths.resource_dir() / "frontend" / "dist"
DEFAULT_PORT = 8000  # bản Desktop; tự tìm cổng trống nếu bận (start script cũ vẫn dùng 8765)

# Cây phân loại tối đa 5 cấp
MAX_TAXONOMY_DEPTH = 5

ALLOWED_IMAGE_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".bmp", ".tif", ".tiff", ".emf", ".wmf"}

# Ảnh mới tải lên / trích từ Word mang tiền tố tạm, được đổi tên theo Smart ID khi lưu câu hỏi
TMP_IMAGE_PREFIX = "tmp_"
IMAGE_MAX_SIDE = 2400  # px — đủ nét cho in ấn, giảm dung lượng ảnh chụp màn hình lớn
SHORT_ANSWER_MAX_LEN = 4  # chuẩn phiếu trả lời ngắn THPT

# ---- Giai đoạn 3: đề thi / trộn đề / xuất Word
MAX_EXAM_CODES = 24
DEFAULT_ATOMIC_MASSES = (
    "H = 1; Li = 7; C = 12; N = 14; O = 16; Na = 23; Mg = 24; Al = 27; P = 31; S = 32; Cl = 35,5; "
    "K = 39; Ca = 40; Cr = 52; Mn = 55; Fe = 56; Cu = 64; Zn = 65; Br = 80; Ag = 108; Ba = 137."
)
DEFAULT_EXAM_SETTINGS = {
    "so_gd": "SỞ GIÁO DỤC VÀ ĐÀO TẠO ...",
    "truong": "TRƯỜNG THPT ...",
    "ky_thi": "ĐỀ KIỂM TRA",
    "mon": "HÓA HỌC",
    "thoi_gian": "50 phút, không kể thời gian phát đề",
    "nam_hoc": "",
    "show_atomic_masses": True,
    "atomic_masses": DEFAULT_ATOMIC_MASSES,
    "codes": [],
    "shuffle_questions": True,
    "shuffle_mcq_options": True,
    "shuffle_tf_statements": False,
}

# ---- Giai đoạn 4: trợ lý AI
AI_PROVIDERS = ("claude", "gemini")
DEFAULT_AI_SETTINGS = {
    "provider": "claude",
    "claude_model": "claude-opus-5-5",
    "gemini_model": "gemini-2.5-pro",
}
CLAUDE_MODEL_SUGGESTIONS = ["claude-opus-5-5", "claude-sonnet-5-5", "claude-haiku-5-5", "claude-sonnet-4-6", "claude-fable-5-2"]
GEMINI_MODEL_SUGGESTIONS = ["gemini-2.5-pro", "gemini-2.5-flash"]
AI_MAX_SIMILAR = 5
AI_TIMEOUT_SECONDS = 600.0
# Chỉ dùng khi kiểm thử với máy chủ giả lập (để trống khi dùng thật)
ANTHROPIC_BASE_URL = os.environ.get("CHEMBANK_ANTHROPIC_BASE_URL") or None
GEMINI_BASE_URL = os.environ.get("CHEMBANK_GEMINI_BASE_URL") or None

# ---- Giai đoạn 5: quản trị & tối ưu
TRASH_DIR = DATA_DIR / "trash" / "images"      # ảnh rác chuyển vào đây trước khi xóa hẳn
ARCHIVES_DIR = DATA_DIR / "archives"           # gói lưu trữ phân tách (.zip)
BACKUPS_DIR = DATA_DIR / "backups"             # bản sao lưu tự động trước khi khôi phục
OPTIMIZE_MAX_WIDTH = 1200                      # px — ảnh rộng hơn được thu nhỏ (≈ 250 dpi khi in rộng 12 cm)
TMP_ORPHAN_MIN_AGE_HOURS = 1                   # ảnh tmp_* mới hơn mốc này có thể đang được soạn => không coi là rác
AUTO_BACKUP_KEEP = 3

DATA_DIR.mkdir(parents=True, exist_ok=True)
IMAGES_DIR.mkdir(parents=True, exist_ok=True)
SAMPLES_DIR.mkdir(parents=True, exist_ok=True)
EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
