#!/bin/bash
# ==========================================================================
#  ChemBank Studio - khởi chạy 1-click trên macOS
#  Lần đầu: mở Terminal, chạy  chmod +x start_mac.command  (chỉ 1 lần)
#  - Python venv đặt NGOÀI thư mục dự án (~/Library/Application Support/ChemBankStudio)
#  - Tự build lại giao diện nếu mã nguồn frontend mới hơn bản build.
# ==========================================================================
set -e
cd "$(dirname "$0")"

PORT="${CHEMBANK_PORT:-8765}"
APPDIR="$HOME/Library/Application Support/ChemBankStudio"
VENV="$APPDIR/venv-mac"

echo ""
echo " =========================================="
echo "   ChemBank Studio - đang khởi động..."
echo " =========================================="
echo ""

fail() {
  echo ""
  echo "[LỖI] $1"
  echo ""
  read -n 1 -s -r -p "Nhấn phím bất kỳ để đóng..."
  exit 1
}

# ---------- 1. Python 3.10+
PY=""
for c in python3.13 python3.12 python3.11 python3.10 python3; do
  if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)'; then
    PY="$c"; break
  fi
done
[ -z "$PY" ] && fail "Cần Python 3.10+. Cài tại https://www.python.org/downloads/ (hoặc: brew install python@3.12)"

if [ ! -x "$VENV/bin/python" ]; then
  echo "[1/3] Tạo môi trường Python tại $VENV ..."
  mkdir -p "$APPDIR"
  "$PY" -m venv "$VENV" || fail "Không tạo được venv."
fi
if ! cmp -s backend/requirements.txt "$VENV/requirements.installed"; then
  echo "[1/3] Cài đặt thư viện Python..."
  "$VENV/bin/python" -m pip install --disable-pip-version-check -q --upgrade pip
  "$VENV/bin/python" -m pip install --disable-pip-version-check -q -r backend/requirements.txt || fail "Cài thư viện Python thất bại."
  cp backend/requirements.txt "$VENV/requirements.installed"
else
  echo "[1/3] Thư viện Python: OK"
fi

# ---------- 2. Build giao diện nếu cần
need_build=0
if [ ! -f frontend/dist/index.html ]; then
  need_build=1
elif [ -n "$(find frontend/src frontend/index.html frontend/package.json frontend/tailwind.config.js frontend/vite.config.ts -newer frontend/dist/index.html -type f 2>/dev/null | head -n 1)" ]; then
  need_build=1
fi

if [ "$need_build" = "1" ]; then
  if ! command -v npm >/dev/null 2>&1; then
    if [ -f frontend/dist/index.html ]; then
      echo "[2/3] Không có Node.js - dùng bản giao diện đã build sẵn."
    else
      fail "Chưa có bản build giao diện và không tìm thấy Node.js. Cài Node.js LTS tại https://nodejs.org/"
    fi
  else
    echo "[2/3] Build giao diện React..."
    pushd frontend >/dev/null
    MARK="node_modules/.chembank-platform"
    if [ "$(cat "$MARK" 2>/dev/null)" != "mac" ]; then
      echo "      Cài đặt thư viện Node (lần đầu có thể mất 1-2 phút)..."
      rm -rf node_modules
      npm install --no-audit --no-fund || fail "npm install thất bại."
      echo "mac" > "$MARK"
    fi
    npm run build || fail "Build giao diện thất bại."
    popd >/dev/null
  fi
else
  echo "[2/3] Giao diện: đã build mới nhất"
fi

# ---------- 3. Chạy máy chủ
echo "[3/3] Chạy máy chủ tại http://127.0.0.1:$PORT"
echo ""
echo " Đóng cửa sổ Terminal này (hoặc Ctrl+C) để TẮT ChemBank Studio."
echo ""
( sleep 3; open "http://127.0.0.1:$PORT" ) &
exec "$VENV/bin/python" -m uvicorn backend.main:app --host 127.0.0.1 --port "$PORT"
