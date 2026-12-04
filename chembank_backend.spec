# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec cho máy chủ ChemBank Studio (backend FastAPI + giao diện React đã build).
#
#   pyinstaller chembank_backend.spec --noconfirm --distpath build/backend --workpath build/pyinstaller
#
# Kết quả (onedir, khởi động nhanh hơn onefile vì không phải giải nén mỗi lần chạy):
#   Windows: build/backend/chembank_backend/chembank_backend.exe  (+ _internal/)
#   macOS  : build/backend/chembank_backend/chembank_backend      (+ _internal/)
# Vỏ Electron (desktop/) chép nguyên thư mục này vào resources/backend của bộ cài.
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

ROOT = Path(SPECPATH).resolve()
DIST = ROOT / "frontend" / "dist"
if not (DIST / "index.html").is_file():
    raise SystemExit("Chưa build giao diện: chạy `cd frontend && npm run build` trước.")

ICON = None
if sys.platform == "win32" and (ROOT / "desktop" / "build" / "icon.ico").is_file():
    ICON = str(ROOT / "desktop" / "build" / "icon.ico")
elif sys.platform == "darwin" and (ROOT / "desktop" / "build" / "icon.icns").is_file():
    ICON = str(ROOT / "desktop" / "build" / "icon.icns")

hiddenimports = (
    collect_submodules("backend")                      # routers/services/exporters nạp động
    + collect_submodules("uvicorn")                    # loops/protocols/lifespan chọn lúc chạy
    + collect_submodules("sqlalchemy.dialects.sqlite")
    + collect_submodules("latex2mathml")
    + collect_submodules("mathml2omml")
    + collect_submodules("openpyxl")
    + collect_submodules("docx")
    + [
        "multipart", "python_multipart",               # form upload (FastAPI)
        "PIL.Image", "PIL.PngImagePlugin", "PIL.JpegImagePlugin", "PIL.GifImagePlugin",
        "PIL.BmpImagePlugin", "PIL.WebPImagePlugin", "PIL.TiffImagePlugin", "PIL.WmfImagePlugin",
        "anthropic", "google.genai",
        "email.mime.multipart", "email.mime.text",
    ]
)

datas = [(str(DIST), "frontend/dist")]
datas += collect_data_files("docx")          # templates/default.docx, default-*.xml
datas += collect_data_files("latex2mathml")  # unimathsymbols.txt
datas += collect_data_files("openpyxl")
datas += collect_data_files("certifi")       # chứng chỉ TLS cho lời gọi AI (Claude/Gemini)

a = Analysis(
    [str(ROOT / "chembank_backend.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    excludes=["tkinter", "matplotlib", "numpy", "pandas", "pytest", "IPython", "PyInstaller", "fitz", "pymupdf"],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="chembank_backend",
    debug=False,
    strip=False,
    upx=False,          # UPX hay bị phần mềm diệt virus báo nhầm
    console=False,      # chạy ngầm, không hiện cửa sổ dòng lệnh đen
    icon=ICON,
)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="chembank_backend")
