# Đóng gói ChemBank Studio thành bộ cài đặt (Windows `.exe` / macOS `.dmg`)

Người dùng cuối **không cần cài Python hay Node.js**: bộ cài chứa sẵn mọi thứ. Chỉ **máy dùng để đóng gói** mới cần
các công cụ dưới đây.

## 1. Kiến trúc bộ cài

```
ChemBank Studio (Electron, desktop/app/main.js)
 ├─ Màn hình chờ (splash.html) ──► chạy ngầm resources/backend/chembank_backend(.exe)  ← PyInstaller, không cửa sổ đen
 │                                    FastAPI phục vụ API + giao diện React trên http://127.0.0.1:8000 (bận => cổng trống khác)
 ├─ Chờ GET /api/health sẵn sàng ──► mở cửa sổ chính "ChemBank Studio" (phóng to toàn màn hình)
 └─ Tắt cửa sổ ──► POST /api/system/shutdown, chờ ≤ 4 s, nếu cần thì buộc dừng cả cây tiến trình
                   (backend cũng tự thoát nếu Electron bị tắt đột ngột: theo dõi --parent-pid)
```

- **Dữ liệu không nằm trong thư mục cài đặt.** Lần đầu mở, ứng dụng hỏi nơi lưu (mặc định `Documents\ChemBankStudio_Data`,
  có thể chọn thư mục OneDrive). Cấu hình ở `%APPDATA%\ChemBankStudio\app_config.json` (Windows) hoặc
  `~/Library/Application Support/ChemBankStudio/app_config.json` (macOS). Gỡ cài đặt / cài bản mới **không xóa dữ liệu**.
- Nhật ký backend: `%APPDATA%\ChemBankStudio\logs\chembank.log` (menu **Tệp → Mở thư mục nhật ký**).
- Phím tắt: Ctrl/⌘+C, V, X, A, Z (sao chép/dán/…; chuột phải có menu sao chép/dán), Ctrl/⌘+R hoặc F5 (tải lại),
  Ctrl/⌘+= / − / 0 (phóng to/thu nhỏ/mặc định), F11 (toàn màn hình), Ctrl/⌘+Shift+O (mở thư mục dữ liệu),
  Ctrl/⌘+, (Cài đặt hệ thống). Chọn thư mục dùng hộp thoại gốc của hệ điều hành; tải file (Word, Excel, sao lưu…) hiện
  hộp thoại **Lưu thành** gốc.

| File / thư mục | Vai trò |
|---|---|
| `chembank_backend.py` | điểm vào backend khi đóng gói (`--port`, `--parent-pid`) |
| `chembank_backend.spec` | cấu hình PyInstaller (hidden imports, gói `frontend/dist`, template python-docx, dữ liệu latex2mathml…) |
| `desktop/package.json` | Electron + cấu hình electron-builder (NSIS, Portable, dmg) |
| `desktop/app/` | `main.js` (vỏ), `preload.js` (cầu nối an toàn cho giao diện), `splash.html`, `assets/icon.png` |
| `desktop/build/` | `icon.ico`, `icon.icns`, `icon.png` (vẽ bằng `desktop/tools/make_icon.py`) |
| `build_installer.ps1` + `build_installer_windows.bat` | build 1-click trên Windows |
| `build_installer_mac.command` | build 1-click trên macOS |
| `.github/workflows/build-desktop.yml` | GitHub Actions: build Windows + macOS song song, đính kèm vào Releases (mục 6) |

## 2. Chuẩn bị máy đóng gói (làm 1 lần)

| | Windows 10/11 (x64) | macOS 12+ (Apple Silicon hoặc Intel) |
|---|---|---|
| Node.js LTS | https://nodejs.org (bản `.msi`) | https://nodejs.org (bản `.pkg`) |
| Python 3.10+ | https://www.python.org/downloads/ (tick **Add python.exe to PATH**) | https://www.python.org/downloads/ |
| Mạng Internet | lần đầu tải thư viện Python, npm, Electron (~300 MB) | như Windows |

Script tự tạo môi trường Python riêng để đóng gói (`%LOCALAPPDATA%\ChemBankStudio\venv-build` hoặc
`~/Library/Application Support/ChemBankStudio/venv-build`), không ảnh hưởng Python hệ thống.

## 3. Đóng gói

### Windows
1. Nháy đúp **`build_installer_windows.bat`** (hoặc trong PowerShell: `powershell -ExecutionPolicy Bypass -File build_installer.ps1`).
2. Script chạy 5 bước: kiểm tra công cụ → build giao diện → PyInstaller → electron-builder → báo kết quả.
   Lần đầu ~10 phút, các lần sau ~5 phút.
3. Kết quả trong `desktop\dist\`:
   - **`ChemBank-Studio-Setup.exe`**: bộ cài NSIS — chọn thư mục cài, tạo shortcut ngoài Desktop + Start Menu, có trình gỡ
     cài đặt trong *Settings → Apps*.
   - **`ChemBank-Studio-Portable.exe`**: chạy ngay không cần cài (chép vào USB được). Mỗi lần mở sẽ tự giải nén vào thư mục
     tạm nên màn hình chờ hiện sau ~15–20 giây (bản cài: ~2 giây, cửa sổ chính ~5 giây).

Tùy chọn: `-SkipFrontend` (giữ `frontend\dist` sẵn có), `-SkipBackend` (giữ `build\backend` sẵn có),
`-Python C:\duong\dan\python.exe` (dùng một Python có sẵn đủ thư viện thay cho venv-build).

### macOS
1. Chép (hoặc đồng bộ OneDrive) thư mục dự án sang Mac. Lần đầu mở Terminal và chạy
   `chmod +x build_installer_mac.command` (nếu file mất quyền thực thi khi đồng bộ).
2. Nháy đúp **`build_installer_mac.command`** (hoặc `bash build_installer_mac.command`).
3. Kết quả: **`desktop/dist/ChemBank-Studio.dmg`** — mở ra, kéo **ChemBank Studio** vào **Applications**.

> PyInstaller **không đóng gói chéo**: bản Windows phải build trên Windows, bản macOS phải build trên Mac. Bản dmg chạy
> trên đúng kiến trúc của máy build (build trên Mac M1/M2/M3 ⇒ dành cho Apple Silicon; trên Mac Intel ⇒ cho Intel).
> Khi chuyển qua lại giữa 2 máy bằng OneDrive, script tự cài lại `node_modules` cho đúng hệ điều hành.

## 4. Thông báo bảo mật khi mở ứng dụng tự đóng gói

Bộ cài **chưa được ký số** (chữ ký số của Microsoft/Apple là dịch vụ trả phí hằng năm), nên lần đầu hệ điều hành sẽ cảnh
báo. Đây là hành vi bình thường với phần mềm tự build.

### Windows — SmartScreen "Windows protected your PC"
1. Bấm **More info** (Thông tin thêm).
2. Bấm **Run anyway** (Vẫn chạy). Chỉ cần làm một lần cho mỗi file.
- Nếu file tải qua trình duyệt/Zalo/email bị chặn: chuột phải file → **Properties** → tick **Unblock** → OK.
- Một số phần mềm diệt virus có thể cách ly `chembank_backend.exe` (báo nhầm thường gặp với file PyInstaller). Thêm thư mục
  cài đặt vào danh sách loại trừ, hoặc gửi file cho hãng diệt virus kiểm tra lại.
- Muốn hết hẳn cảnh báo: mua chứng chỉ ký mã (Code Signing, nên chọn loại EV) rồi đặt biến môi trường
  `CSC_LINK` (đường dẫn file `.pfx`) và `CSC_KEY_PASSWORD` trước khi chạy script, đồng thời bỏ dòng
  `CSC_IDENTITY_AUTO_DISCOVERY=false` trong `build_installer.ps1`.

### macOS — Gatekeeper "ChemBank Studio cannot be opened because the developer cannot be verified"
Ứng dụng được ký **ad-hoc** (không có Developer ID). Cách mở lần đầu:
1. Trong **Applications**, **chuột phải (Control-click) ChemBank Studio → Open**, rồi bấm **Open** trong hộp thoại.
2. macOS 15 (Sequoia) trở lên: nếu không có nút Open, vào **System Settings → Privacy & Security**, kéo xuống mục
   *"ChemBank Studio was blocked…"* → **Open Anyway** → nhập mật khẩu máy → mở lại ứng dụng.
3. Nếu báo **"ChemBank Studio is damaged and can't be opened"** (thường gặp khi dmg được tải qua Internet/AirDrop), mở
   Terminal và chạy:
   ```bash
   xattr -cr "/Applications/ChemBank Studio.app"
   ```
   rồi mở lại ứng dụng.
- Muốn phân phối không cảnh báo: cần tài khoản Apple Developer (99 USD/năm), đặt `CSC_LINK`/`CSC_KEY_PASSWORD` cho chứng chỉ
  *Developer ID Application*, đổi `"identity": "-"` trong `desktop/package.json` thành tên chứng chỉ, bật `hardenedRuntime`
  và cấu hình notarize (xem tài liệu electron-builder: *Code Signing* / *Notarize*).

## 5. Kiểm tra nhanh sau khi cài

1. Mở **ChemBank Studio** từ shortcut: màn hình chờ hiện vài giây rồi cửa sổ chính mở phóng to.
2. Lần đầu: hộp thoại chọn thư mục dữ liệu → **Dùng thư mục mặc định** hoặc chọn thư mục OneDrive.
   Muốn dùng tiếp ngân hàng câu hỏi cũ: chọn thư mục `data` của bản chạy bằng script (có `chembank.db`) → ứng dụng nhận ra
   dữ liệu có sẵn; hoặc dùng *Quản trị → Xuất & Sao lưu → Khôi phục* từ file sao lưu `.zip`.
3. Đóng cửa sổ → mở *Task Manager* (Windows) / *Activity Monitor* (macOS): không còn tiến trình `chembank_backend`.

## 6. Build tự động trên GitHub (Windows + macOS song song)

Không có máy Mac vẫn có được file `.dmg`: GitHub Actions chạy 2 máy ảo `windows-latest` và `macos-latest` cùng lúc
(cấu hình: [.github/workflows/build-desktop.yml](.github/workflows/build-desktop.yml)), mỗi máy chạy đúng script build
1-click ở trên, rồi đính kèm `ChemBank-Studio-Setup.exe`, `ChemBank-Studio-Portable.exe`, `ChemBank-Studio.dmg` vào mục
**Releases**.

### Lần đầu: đưa mã nguồn lên GitHub
1. Tạo kho trên https://github.com/new — nên chọn **Private**. Không tick tạo README/.gitignore.
2. Trong thư mục dự án (PowerShell / Terminal), thay `TEN/chembank-studio` bằng kho vừa tạo:
   ```powershell
   git remote add origin https://github.com/TEN/chembank-studio.git
   git push -u origin main
   ```
   Chỉ mã nguồn được đẩy lên: `data/` (CSDL, ảnh, sao lưu), `node_modules`, `build/`, `desktop/dist/` đều nằm trong
   `.gitignore`. API key AI lưu trong CSDL nên **không** lên GitHub.

### Mỗi lần ra phiên bản mới
1. Commit xong thay đổi, ghi CHANGELOG như thường lệ.
2. Gắn tag bắt đầu bằng `v` rồi đẩy tag lên:
   ```powershell
   git tag -a v1.1.0 -m "ChemBank Studio 1.1.0"
   git push origin main
   git push origin v1.1.0
   ```
3. Mở tab **Actions** trên GitHub để xem tiến độ (khoảng 15–20 phút). Xong, vào **Releases** → *ChemBank Studio v1.1.0* →
   tải `.exe` cho máy Windows, `.dmg` cho MacBook.

- Tag mốc ổn định dạng `vX.Y-stable` (VD `v1.1-stable`) **không** kích hoạt build: đẩy lên GitHub chỉ để làm mốc quay lại.
- **Chỉ build thử, không tạo Release**: tab **Actions** → *Build Desktop Installers* → **Run workflow**. Bộ cài nằm ở mục
  **Artifacts** cuối trang của lần chạy đó (giữ 30 ngày, dạng `.zip`).
- **Build lỗi**: bấm vào job đỏ (Windows hoặc macOS) để xem bước lỗi. Hai hệ điều hành build độc lập; Release chỉ được
  tạo khi **cả hai** thành công. Sửa xong, xóa tag cũ rồi đẩy lại (hoặc dùng tag mới `v1.1.1`):
  `git tag -d v1.1.0` → `git push origin :refs/tags/v1.1.0` → gắn và đẩy lại tag.
- `macos-latest` là Mac **Apple Silicon** ⇒ dmg dành cho M1/M2/M3/M4. Cần bản cho Mac Intel: thêm một dòng vào
  `matrix.include` dùng máy `macos-15-intel` và đổi tên file dmg tương ứng.
- Chi phí: kho **Public** miễn phí; kho **Private** dùng hạn mức phút miễn phí hằng tháng của tài khoản, trong đó phút máy
  macOS tính gấp 10 lần (xem *Settings → Billing*).
- Bản trên Release vẫn chưa ký số ⇒ lần đầu mở vẫn gặp SmartScreen/Gatekeeper như mục 4.

## 7. Xử lý sự cố

| Hiện tượng | Cách xử lý |
|---|---|
| Màn hình chờ báo "Máy chủ ChemBank không khởi động được" | Bấm **Mở thư mục nhật ký**, xem cuối file `chembank.log`. Thường do thư mục dữ liệu không ghi được hoặc phần mềm diệt virus chặn `chembank_backend`. |
| Băng vàng "Không tìm thấy thư mục dữ liệu đã chọn" | Ổ ngoài/OneDrive chưa sẵn sàng. Đợi đồng bộ xong rồi khởi động lại, hoặc chọn lại thư mục trong **Cài đặt hệ thống**. |
| Script báo lỗi ở bước PyInstaller | Xóa thư mục `build\` rồi chạy lại. Kiểm tra Python ≥ 3.10 và mạng Internet. |
| Lỗi `Cannot create symbolic link` khi electron-builder giải nén `winCodeSign` | Bật **Developer Mode** (Settings → For developers) hoặc chạy script bằng quyền Administrator một lần. |
| macOS báo thiếu quyền thực thi `.command` | `chmod +x build_installer_mac.command` |
| Chạy thử vỏ Electron khi phát triển (không cần build bộ cài) | `cd desktop && npm install && npm start` — dùng `build/backend` nếu đã có, nếu không thì chạy `python chembank_backend.py` (đặt `CHEMBANK_PYTHON` trỏ tới python có đủ thư viện). |
