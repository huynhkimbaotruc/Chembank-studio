# Nhật ký nâng cấp — ChemBank Studio

Mọi thay đổi đáng chú ý của dự án được ghi ở đây, mục mới nhất ở trên cùng.
Định dạng theo [Keep a Changelog](https://keepachangelog.com/vi/1.1.0/). Mỗi mốc ổn định có một Git tag tương ứng,
quay lại được bằng `python restore_checkpoint.py` (xem README, mục 9).

Nhóm thay đổi: **Thêm** (tính năng mới) · **Thay đổi** · **Sửa lỗi** · **Gỡ bỏ** · **Bảo mật**.

---

## [Chưa phát hành]

_(Các thay đổi sau `v1.0-stable` ghi vào đây, khi ổn định thì đặt số phiên bản + tag.)_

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
