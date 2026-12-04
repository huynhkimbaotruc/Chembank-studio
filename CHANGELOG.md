# Nhật ký nâng cấp — ChemBank Studio

Mọi thay đổi đáng chú ý của dự án được ghi ở đây, mục mới nhất ở trên cùng.
Định dạng theo [Keep a Changelog](https://keepachangelog.com/vi/1.1.0/). Mỗi mốc ổn định có một Git tag tương ứng,
quay lại được bằng `python restore_checkpoint.py` (xem README, mục 9).

Nhóm thay đổi: **Thêm** (tính năng mới) · **Thay đổi** · **Sửa lỗi** · **Gỡ bỏ** · **Bảo mật**.

---

## [Chưa phát hành]

_(Các thay đổi sau `v1.1.0` ghi vào đây, khi ổn định thì đặt số phiên bản + tag.)_

### Thêm — Nhật ký tiến trình & mốc quay lại (2026-12-04)
- CLAUDE.md mục 16: bảng các mốc Git (tag, commit, nội dung, lưu ý khi quay về), trạng thái hiện tại và việc chưa kiểm
  chứng, quy trình cho lần nâng cấp tiếp theo, cách rollback mã nguồn / dữ liệu / bản Desktop / GitHub.
- Tag mốc ổn định `v1.1-stable` (người dùng xác nhận ổn định). GitHub Actions bỏ qua tag `v*-stable` (chỉ để sao lưu).

---

## [1.1.0] — 2026-12-04

Phiên bản Desktop đầu tiên: bộ cài Windows/macOS, thư mục dữ liệu cấu hình được, build tự động trên GitHub. Git tag `v1.1.0`
(đẩy tag này lên GitHub ⇒ GitHub Actions tạo Release kèm bộ cài).

### Thêm — Build bộ cài tự động bằng GitHub Actions (2026-12-04)
Mốc an toàn trước khi sửa: tag `backup-before-github-actions`.
- `.github/workflows/build-desktop.yml`: đẩy tag `v*` (hoặc bấm *Run workflow*) ⇒ 2 máy ảo `windows-latest` và
  `macos-latest` chạy song song script build 1-click (giao diện → PyInstaller → electron-builder); khi chạy từ tag, tạo
  GitHub Release đính kèm `ChemBank-Studio-Setup.exe`, `ChemBank-Studio-Portable.exe`, `ChemBank-Studio.dmg`.
- `BUILD_INSTALLER.md` mục 6: đưa mã nguồn lên GitHub, gắn tag để ra phiên bản, build thử, xử lý lỗi, Mac Intel, chi phí.

### Thêm — Bộ cài Desktop: PyInstaller + Electron (2026-12-04)
Mốc an toàn trước khi sửa: tag `backup-before-desktop-installer`.
- **Backend độc lập** `chembank_backend.exe` (PyInstaller, `chembank_backend.spec`): gói sẵn giao diện React, python-docx,
  latex2mathml, mathml2omml, openpyxl, Pillow, SDK Claude/Gemini; chạy ngầm không cửa sổ đen, log ra file; tự thoát khi
  ứng dụng mẹ bị tắt đột ngột (`--parent-pid`).
- **Vỏ Electron** (`desktop/`): màn hình chờ trong lúc khởi động backend, cửa sổ chính phóng to tiêu đề "ChemBank Studio"
  khi `/api/health` sẵn sàng, menu tiếng Việt + phím tắt chuẩn (sao chép/dán, tải lại, phóng to/thu nhỏ, toàn màn hình),
  menu chuột phải, hộp thoại chọn thư mục và **Lưu thành** gốc của HĐH, chỉ chạy 1 bản; đóng cửa sổ ⇒ tắt sạch backend.
- **Biểu tượng ứng dụng** (lục giác benzen + bình tam giác, xanh ngọc – navy): `icon.ico`, `icon.icns`, `icon.png`
  (`desktop/tools/make_icon.py`).
- **Build 1-click**: `build_installer_windows.bat` (→ `ChemBank-Studio-Setup.exe` NSIS có shortcut Desktop +
  `ChemBank-Studio-Portable.exe`), `build_installer_mac.command` (→ `ChemBank-Studio.dmg`); hướng dẫn `BUILD_INSTALLER.md`
  (kể cả SmartScreen / Gatekeeper).
- Trang Cài đặt hệ thống: nút "Mở thư mục dữ liệu" khi chạy trong app Desktop.
- Đã kiểm tra trên Windows 10: backend .exe 19/19; app đã đóng gói (bản cài và Portable) 12/12 mỗi bản — màn hình chờ,
  cửa sổ phóng to, khởi động lại cùng cổng, đóng cửa sổ không còn tiến trình `chembank_backend`.

### Thêm — Chuẩn bị đóng gói Desktop (2026-12-04)
Mốc an toàn trước khi sửa: tag `checkpoint-before-desktop-packaging`.
- **Thư mục dữ liệu tách khỏi thư mục cài đặt** (`backend/app_paths.py`): cấu hình lưu ở `app_config.json` trong
  `%APPDATA%\ChemBankStudio` (Windows) / `~/Library/Application Support/ChemBankStudio` (macOS).
  Thứ tự ưu tiên: biến `CHEMBANK_DATA_DIR` → `app_config.json` → mặc định (`Documents/ChemBankStudio_Data` ở bản Desktop,
  `data/` cạnh mã nguồn khi chạy bằng script như cũ). CSDL, ảnh và `exports/` cùng nằm trong thư mục này.
  Thư mục đã chọn bị mất (ổ ngoài/OneDrive chưa sẵn sàng) ⇒ dùng tạm mặc định + băng cảnh báo, không tự tạo thư mục rỗng.
- **Trang "Cài đặt hệ thống"** (nút bánh răng trên thanh tiêu đề): xem thư mục đang dùng, đổi thư mục bằng hộp thoại của
  hệ điều hành hoặc nhập tay, 3 cách đổi — dùng dữ liệu có sẵn (VD OneDrive từ máy khác) / chép dữ liệu hiện tại sang /
  bắt đầu ngân hàng mới; không bao giờ ghi đè `chembank.db` sẵn có. **Hộp thoại lần đầu** ở bản Desktop hỏi nơi lưu dữ liệu.
- **Launcher Desktop** (`backend/desktop.py`, `chembank_desktop.py`): FastAPI phục vụ cả API lẫn bản build React trên một
  cổng (8000, bận thì tự tìm cổng trống); chờ `/api/health` sẵn sàng rồi mới mở giao diện; tự khởi động lại máy chủ sau khi
  đổi thư mục dữ liệu; chỉ một bản chạy cùng lúc; ghi log ra file khi không có cửa sổ console.
- API mới `/api/system/*` (info, inspect-folder, data-dir, pick-folder, restart, shutdown); `/api/health` trả thêm
  `ready, app, version, data_dir, mode, frontend, pid, uptime`.
- Đã kiểm tra: chế độ Production (20/20 bước: cổng dự phòng, health, giao diện cùng cổng, chép + khởi động lại, chặn ghi đè,
  cảnh báo thư mục mất, tắt từ API), chế độ chạy bằng script cũ không đổi, bộ kiểm thử 10.000 câu của Giai đoạn 5 đạt.

---

## [1.0-stable] — 2026-12-04

Phiên bản chạy ổn định đầu tiên, gồm đủ 5 giai đoạn. Ứng dụng báo `APP_VERSION = 5.0.0` (số giai đoạn); Git tag `v1.0-stable`.

### Thêm — Giai đoạn 1: Nền tảng ngân hàng câu hỏi
- Cây phân loại 5 cấp (Khối/Chuyên đề › Chương › Bài › Dạng › LT/BT): thêm, sửa, đổi mã, kéo thả sắp xếp, xóa nhánh (cảnh báo khi còn câu hỏi).
- Dữ liệu mẫu GDPT 2018 — *Kết nối tri thức* Hóa 10/11/12 và nhánh Bồi dưỡng HSG (Điện hóa, Điện phân, Kim loại chuyển tiếp, Phức chất, Cơ chế phản ứng hữu cơ) + 12 câu mẫu.
- Smart ID tự cấp theo nhánh (`H11-C01-B02-D01-BT-0001`), cho phép ID tùy chỉnh, đổi mã nhánh có thể cập nhật lại ID.
- CRUD câu hỏi 4 dạng thức (Nhiều lựa chọn, Đúng–Sai, Trả lời ngắn, Tự luận) × 4 mức độ (NB/TH/VD/VDC), hiển thị công thức bằng KaTeX + `\ce{}`.
- Tìm kiếm theo từ khóa / LaTeX / Smart ID; lọc theo mức độ, dạng thức, LT/BT, đã dùng/chưa dùng.
- Giỏ đề (kéo thả thứ tự, thống kê mức độ, dán danh sách ID), lưu đề, đếm "Đã dùng: X lần" + lịch sử sử dụng.
- Giao diện 3 cột thu gọn được, Light/Dark Mode.
- SQLite `journal_mode=DELETE` (không sinh .wal/.shm) để đồng bộ OneDrive an toàn; script chạy 1-click cho Windows và macOS.

### Thêm — Giai đoạn 2: Trình soạn thảo & Import
- Trình soạn thảo chia đôi màn hình, xem trước trực tiếp, báo lỗi LaTeX; thanh công cụ Hóa học (chỉ số, mũi tên phản ứng, điều kiện…).
- Dán / kéo thả ảnh: tự nén, lưu tạm rồi đặt tên theo Smart ID khi lưu câu; dọn ảnh tạm mồ côi khi khởi động.
- Kiểm tra dạng thức theo cấu trúc THPT 2025 (MCQ ≥ 2 phương án, Đ/S đủ 4 ý, trả lời ngắn ≤ 4 ký tự).
- Import hàng loạt từ Word (`.docx`: tách câu, phương án, đáp án theo dòng hoặc định dạng, lời giải, ảnh nhúng, thẻ `[Mức độ:]`…) và JSON; trang xem trước, sửa nhanh, gán nhánh hàng loạt; file mẫu tải về.

### Thêm — Giai đoạn 3: Tạo đề, trộn đề, xuất Word
- 3 cách tạo đề: tick chọn, nhập theo danh sách ID, sinh theo ma trận (nhánh × LT/BT × mức độ × dạng thức × số câu) + nút đổi câu tương đương, ưu tiên câu ít dùng.
- Thiết lập header đề (Sở/Trường/Kỳ thi/Năm học/Môn/Thời gian), bảng nguyên tử khối.
- Trộn nhiều mã đề theo cấu trúc 4 phần THPT 2025 (đảo câu, đảo phương án — khóa phương án kiểu "Cả A và B", đảo ý Đ/S).
- Xuất Word chuẩn mẫu Bộ với công thức Equation gốc (LaTeX/mhchem → OMML), bảng đáp án các mã, bảng đối chiếu, hướng dẫn giải; tải gói `.zip`.

### Thêm — Giai đoạn 4: Trợ lý AI
- Trang Cài đặt AI: key + model cho Claude (Anthropic) và Gemini (Google), kiểm tra kết nối, key chỉ hiện 4 ký tự cuối.
- Sinh 1–5 câu tương tự từ một câu gốc (tương đương / khó hơn / đổi dạng thức / yêu cầu riêng), chuẩn hóa + cảnh báo, sửa tại chỗ, lưu vào ngân hàng với nguồn `AI (<model>) từ <ID>`.

### Thêm — Giai đoạn 5: Quản trị & Tối ưu dữ liệu
- Bảng thống kê: theo Khối/Chương/mức độ/dạng thức, tỉ lệ LT/BT, tần suất sử dụng, năm học, 12 tháng; dung lượng CSDL và thư mục ảnh.
- Tối ưu 1-click: nén ảnh hàng loạt (thu nhỏ > 1200 px, PNG bảng màu / JPEG, tự sửa đường dẫn), dọn ảnh rác có thùng rác, chống phân mảnh CSDL (REINDEX/VACUUM) + chỉ mục tìm kiếm toàn văn FTS5 (≈ 10–70 ms trên 10.000 câu).
- Lưu trữ phân tách theo Khối/Chương hoặc năm học: đóng gói `.zip`, tùy chọn gỡ khỏi CSDL chính, nạp lại bất cứ lúc nào.
- Xuất Excel (mỗi Chương một sheet, 13 cột) và tài liệu chuyên đề Word (bìa, A. Lý thuyết, B. Bài tập, đáp án & lời giải).
- Sao lưu toàn hệ thống `ChemBank_Backup_YYYY-MM-DD.zip` và khôi phục 1-click (tự lưu bản an toàn trước khi khôi phục).

### Thêm — Quản lý phiên bản
- Khởi tạo Git, `.gitignore` (không lưu dữ liệu `data/`, `node_modules/`, `dist/`…), `.gitattributes` (CRLF cho `.bat`, LF cho `.command`).
- `CHANGELOG.md` (file này) và công cụ `restore_checkpoint.py` để quay mã nguồn về một mốc đã lưu.
