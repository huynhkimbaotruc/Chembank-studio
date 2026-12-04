#!/bin/bash
# Đóng gói ChemBank Studio thành ChemBank-Studio.dmg trên macOS (nháy đúp trong Finder, hoặc: bash build_installer_mac.command)
#   Giao diện (npm run build) -> Backend (PyInstaller) -> Bộ cài (electron-builder: dmg)
# Phải chạy TRÊN MÁY MAC (PyInstaller không biên dịch chéo). Bản dmg dùng kiến trúc của máy build (Apple Silicon hoặc Intel).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"
export PYTHONUTF8=1
START=$(date +%s)
step() { echo; echo "==== [$1/5] $2 ===="; }
fail() { echo; echo "LỖI: $1"; read -r -p "Nhấn Enter để đóng..." _ || true; exit 1; }

step 1 "Kiểm tra công cụ (Node.js, Python)"
command -v npm >/dev/null || fail "Chưa có Node.js (https://nodejs.org, bản LTS)."
echo "Node $(node --version)"
PY="${CHEMBANK_BUILD_PYTHON:-}"
if [ -z "$PY" ]; then
  VENV="$HOME/Library/Application Support/ChemBankStudio/venv-build"
  PY="$VENV/bin/python"
  if [ ! -x "$PY" ]; then
    command -v python3 >/dev/null || fail "Chưa có Python 3.10+ (https://www.python.org/downloads/)."
    python3 -m venv "$VENV" || fail "Không tạo được venv tại $VENV"
  fi
  "$PY" -m pip install --disable-pip-version-check -q -r backend/requirements.txt pyinstaller || fail "Cài thư viện Python thất bại"
fi
echo "Python: $PY ($("$PY" --version))"

step 2 "Build giao diện (React + Vite)"
MARK="frontend/node_modules/.chembank-platform"
if [ ! -f "$MARK" ] || [ "$(cat "$MARK")" != "mac" ]; then
  (cd frontend && npm install --no-audit --no-fund) || fail "npm install (frontend) thất bại"
  echo mac > "$MARK"
fi
(cd frontend && npm run build) || fail "Build giao diện thất bại"

step 3 "Đóng gói backend Python (PyInstaller)"
[ -f desktop/build/icon.icns ] || "$PY" desktop/tools/make_icon.py
"$PY" -m PyInstaller chembank_backend.spec --noconfirm --distpath build/backend --workpath build/pyinstaller --log-level WARN || fail "PyInstaller thất bại"
[ -x build/backend/chembank_backend/chembank_backend ] || fail "Không thấy build/backend/chembank_backend/chembank_backend"

step 4 "Đóng gói bộ cài (Electron + electron-builder)"
DMARK="desktop/node_modules/.chembank-platform"
if [ ! -d desktop/node_modules/electron ] || [ ! -f "$DMARK" ] || [ "$(cat "$DMARK")" != "mac" ]; then
  rm -rf desktop/node_modules
  (cd desktop && npm install --no-audit --no-fund) || fail "npm install (desktop) thất bại"
  echo mac > "$DMARK"
fi
export CSC_IDENTITY_AUTO_DISCOVERY=false   # không ký bằng chứng chỉ Developer ID (ký ad-hoc, xem BUILD_INSTALLER.md)
rm -f desktop/dist/ChemBank-Studio.dmg
(cd desktop && npm run dist:mac) || fail "electron-builder thất bại"

step 5 "Kết quả"
[ -f desktop/dist/ChemBank-Studio.dmg ] || fail "Không thấy desktop/dist/ChemBank-Studio.dmg"
ls -lh desktop/dist/ChemBank-Studio.dmg
echo "Thời gian: $(( $(date +%s) - START )) giây"
open desktop/dist 2>/dev/null || true
