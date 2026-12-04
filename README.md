# ChemBank Studio

ChemBank Studio là hệ thống quản lý ngân hàng câu hỏi và tạo đề thi Hóa học THPT, chạy trên chính máy của bạn (localhost).
Ứng dụng chạy được trên cả Windows và macOS. Dữ liệu có thể đồng bộ qua OneDrive.

## Tính năng (Giai đoạn 1)

- **Cây phân loại 5 cấp**: Khối/Chuyên đề › Chương › Bài › Dạng › Lý thuyết/Bài tập. Ở mọi cấp đều có thể thêm, sửa tên, đổi mã viết tắt, kéo thả sắp xếp hoặc xóa. Mỗi nhánh hiển thị số câu hỏi.
- **Dữ liệu mẫu**: chương trình GDPT 2018, bộ sách *Kết nối tri thức* (Hóa 10, 11, 12) và nhánh *Bồi dưỡng HSG* gồm Điện hóa, Điện phân, Kim loại chuyển tiếp, Phức chất, Cơ chế phản ứng hữu cơ.
- **Smart ID**: mỗi câu hỏi được tự cấp một mã, ví dụ `H11-C01-B02-D01-BT-0001`. Bạn có thể đặt mã tùy chỉnh và sao chép mã bằng 1 click.
- **Tìm kiếm**: theo từ khóa, theo mã LaTeX hoặc dán Smart ID trực tiếp vào ô tìm kiếm.
- **Bộ lọc**: mức độ (NB/TH/VD/VDC), dạng thức (Nhiều lựa chọn / Đúng-Sai / Trả lời ngắn / Tự luận), Lý thuyết/Bài tập, trạng thái Chưa dùng/Đã dùng.
- **Giỏ đề thi**:
  - thêm câu hỏi vào giỏ, kéo thả để sắp thứ tự
  - xem thống kê phân bổ mức độ
  - **dán danh sách Smart ID để bốc câu vào giỏ**
  - lưu thành đề thi
- **Theo dõi sử dụng**: mỗi câu ghi "Đã dùng: X lần" và lịch sử các đề đã dùng câu đó.
- **Giao diện**: Light Mode và Dark Mode. Công thức hiển thị bằng KaTeX, hỗ trợ `\ce{}` cho phương trình hóa học. Bố cục 3 cột, mỗi cột thu gọn được.

## Tính năng mới (Giai đoạn 5): Quản trị & Tối ưu dữ liệu

Trang **Quản trị** (thanh trên cùng) có 4 tab:

- **Thống kê**:
  - số câu theo Khối, Chương, mức độ, dạng thức
  - tỉ lệ Lý thuyết/Bài tập
  - câu chưa từng dùng và 10 câu dùng nhiều nhất
  - số câu theo năm học và theo 12 tháng gần nhất
  - dung lượng thật của `chembank.db` và thư mục ảnh
- **Tối ưu 1-click**:
  - **Nén ảnh hàng loạt**:
    - ảnh rộng hơn 1200 px được thu nhỏ (vẫn nét khi in Word)
    - sơ đồ nén PNG bảng màu, ảnh chụp chuyển sang JPEG
    - đường dẫn ảnh trong câu hỏi được cập nhật tự động
    - bấm **Thử (không ghi)** để xem trước dung lượng tiết kiệm được
  - **Dọn ảnh rác**: liệt kê ảnh không câu hỏi nào dùng. Ảnh xóa đi được chuyển vào thùng rác và khôi phục được.
  - **Chống phân mảnh CSDL**: kiểm tra toàn vẹn, dựng lại chỉ mục tìm kiếm, `VACUUM`. Tìm kiếm trên kho 10.000 câu mất khoảng 10–70 ms.
- **Lưu trữ phân tách**:
  - đóng gói một Khối/Chương hoặc các câu của một năm học cũ thành gói `.zip` riêng
  - tùy chọn gỡ các câu đó khỏi CSDL chính cho nhẹ máy, có thể giữ lại câu đã dùng trong đề
  - **Nạp lại** gói bất cứ lúc nào: câu đã có được bỏ qua, nhánh cây bị thiếu được tạo lại
- **Xuất & Sao lưu**:
  - **Excel**: toàn bộ hoặc các Khối/Chương chọn, mỗi Chương một sheet (13 cột: Smart ID … Số lần đã dùng)
  - **Tài liệu chuyên đề Word** cho một Chương hoặc Chuyên đề HSG gồm:
    - trang bìa
    - A. Lý thuyết
    - B. Các dạng bài tập
    - đáp án và hướng dẫn giải, có công thức Equation gốc
  - **Sao lưu/Khôi phục toàn hệ thống**: xem mục 7.

## Tính năng Giai đoạn 4: Trợ lý AI sinh câu tương tự

- **Trang “Cài đặt AI”** (thanh trên cùng): nhập API key của **Claude (Anthropic)** và/hoặc **Gemini (Google AI)**, chọn nhà cung cấp mặc định và model (mặc định `claude-opus-5-5` và `gemini-2.5-pro`; gõ tên model khác được, ví dụ `claude-sonnet-4-6`). Nút **Kiểm tra kết nối** kiểm tra key và model.
  - Key được lưu trong `data/chembank.db` và **không được mã hóa**. Giao diện chỉ hiện 4 ký tự cuối của key.
  - Nếu thư mục dự án đồng bộ qua OneDrive thì key cũng nằm trên OneDrive, vì vậy không chia sẻ thư mục `data/`.
  - Nên đặt giới hạn chi tiêu cho key trên trang quản lý của nhà cung cấp.
- **Nút “AI”** trên mỗi thẻ câu hỏi (Sinh câu tương tự) mở hộp thoại:
  - Chọn số câu (1–5) và chế độ: **Tương đương hoàn toàn** (đổi chất và số liệu), **Nâng cấp tư duy** (tăng 1 mức độ), **Chuyển đổi dạng thức** (VD: 4 lựa chọn thành Đúng/Sai hoặc Trả lời ngắn), hoặc **Yêu cầu riêng**.
  - AI soạn theo danh pháp IUPAC của chương trình GDPT 2018, tự kiểm tra lời giải và trả về đúng cấu trúc câu hỏi của ChemBank.
  - Mỗi câu được xem trước bằng KaTeX, kèm cảnh báo nếu sai dạng thức. Bấm **Sửa** để chỉnh đề, phương án, đáp án, lời giải ngay tại chỗ.
  - Tick các câu muốn giữ rồi bấm **Lưu vào Ngân hàng**: câu mới vào cùng nhánh với câu gốc, được cấp Smart ID nối tiếp, có tag `AI` và ghi nguồn.
  - Nội dung do AI soạn vẫn có thể sai. Thầy cô nên kiểm tra phản ứng, số liệu và đáp án trước khi lưu.

## Tính năng Giai đoạn 3: Tạo đề, Trộn đề, Xuất Word

- **3 cách tạo đề** (tab *Giỏ đề thi* ở cột phải trong Workspace):
  1. **Chọn thủ công**: duyệt Chương / Bài / Dạng ở cây bên trái, bấm **Chọn vào đề** trên từng câu, hoặc **Chọn cả N câu** để lấy hết các câu đang hiển thị.
  2. **Nhập nhanh theo ID**: dán danh sách Smart ID và bấm *Kiểm tra*. Ứng dụng báo mã nào hợp lệ, mã nào không có trong ngân hàng, rồi nạp đúng các câu đó vào đề.
  3. **Sinh theo ma trận**:
     - Mỗi dòng gồm: nhánh (Chương / Bài / Dạng / LT-BT), LT/BT, mức độ, dạng thức và số câu. Cột *Có sẵn* cho biết ngân hàng còn đủ câu hay không.
     - Bật **Ưu tiên câu ít dùng nhất** để bốc các câu ít xuất hiện trong đề cũ.
     - Sau khi sinh, mỗi câu trong giỏ có nút **⟳ Đổi câu tương đương**: bốc ngẫu nhiên câu khác cùng Dạng bài, mức độ và dạng thức.
- **Trộn đề chuẩn THPT 2025** (trang *Đề thi đã lưu* → tab *Trộn đề & Xuất Word*):
  - Nhập mã đề, ví dụ `101, 102, 103, 104`.
  - Câu hỏi được nhóm theo thứ tự Phần I (Nhiều lựa chọn) → II (Đúng/Sai) → III (Trả lời ngắn) → IV (Tự luận), và đảo thứ tự trong từng phần.
  - Phần I được đảo phương án A–D. Câu có phương án kiểu "Cả A và B" được giữ nguyên thứ tự.
  - Phần II có tùy chọn đảo ý a–d.
- **Xuất Word (.docx)**:
  - Công thức là **Equation gốc của Word**, sửa được trực tiếp trên Windows và macOS.
  - Khổ A4, Times New Roman 12; header Sở GD&ĐT / Trường / Mã đề; bảng "Cho biết nguyên tử khối" bật/tắt và sửa được.
  - Phương án tự xếp 4 cột, 2 cột hoặc 1 cột theo độ dài.
  - Nút **Tải trọn bộ (.zip)** gồm: đề gốc, từng mã đề, và file **Đáp án & Hướng dẫn giải** (bảng đáp án đối chiếu các mã đề, bảng vị trí câu, lời giải chi tiết).
- **Số lần dùng**: mỗi lần *Lưu đề thi*, các câu trong đề được cộng 1 lần dùng và ghi vào lịch sử. Trộn ra nhiều mã đề từ cùng một đề không cộng thêm.

## Tính năng Giai đoạn 2

- **Trình soạn thảo chia đôi màn hình**: bên trái nhập liệu, bên phải xem trước KaTeX ngay khi gõ. Lỗi LaTeX được liệt kê ở bên xem trước.
  - Chọn vị trí trong cây bằng các ô chọn nối tiếp Khối → Chương → Bài → Dạng → LT/BT. Smart ID dự kiến hiện ngay bên dưới.
  - **Thanh công cụ Hóa học**: chỉ số `_{ }` `^{ }`, mũi tên phản ứng (có điều kiện, nhiệt độ, xúc tác), thuận nghịch, kết tủa ↓, khí ↑, trạng thái (s)/(l)/(g)/(aq), phân số, hệ phương trình… Bấm nút sẽ chèn vào ô đang soạn và đặt con trỏ vào giữa dấu ngoặc. Nếu con trỏ đang ở ngoài công thức, mã được tự bọc trong `$…$`.
  - **Dán ảnh** (Ctrl+V / Cmd+V) hoặc **kéo thả ảnh** vào ô Đề bài và Lời giải. Ảnh được nén (cạnh dài tối đa 2400px, sơ đồ giữ dạng PNG cho nét) và đặt tên theo Smart ID khi lưu, ví dụ `H10-C01-B01-D01-LT-0001_1.png`.
  - 4 dạng thức:
    - Nhiều lựa chọn A–D
    - Đúng/Sai 4 mệnh đề a–d
    - Trả lời ngắn: đáp số tối đa **4 ký tự**, kể cả dấu phẩy và dấu trừ
    - Tự luận: hướng dẫn giải và thang điểm
- **Import hàng loạt** (tab *Import Word/JSON*) từ file `.docx` hoặc `.json`:
  - Xem trước từng câu, kèm cảnh báo (thiếu đáp án, lỗi LaTeX, đáp án nhận theo định dạng…). Có thể sửa nhanh từng câu.
  - Gán hàng loạt vị trí trong cây, Dạng bài và Mức độ.
  - Bấm **Import & Cấp Smart ID** để lưu. Dạng bài hoặc nhánh LT/BT chưa có sẽ được tạo tự động.
  - File mẫu nằm trong `data/samples/`: `sample_import.docx` và `sample_import.json`.

---

## 1. Cài đặt (chỉ làm 1 lần trên mỗi máy)

| Phần mềm | Phiên bản | Tải về |
|---|---|---|
| **Python** | 3.10 trở lên | https://www.python.org/downloads/ (trên Windows: **tick "Add python.exe to PATH"**) |
| **Node.js** | LTS (20 hoặc 22) | https://nodejs.org/ |

> Node.js chỉ cần để *build giao diện*. Nếu thư mục `frontend/dist` đã có sẵn (đã build trên máy khác qua OneDrive), máy đó chỉ cần Python.

## 2. Khởi chạy

### Windows
Nhấp đúp **`start_windows.bat`**.

### macOS
Lần đầu tiên, mở Terminal trong thư mục dự án và chạy:
```bash
chmod +x start_mac.command
```
Từ lần sau, chỉ cần nhấp đúp **`start_mac.command`**. Nếu macOS chặn, hãy nhấp chuột phải vào file, chọn *Open*, rồi chọn *Open*.

Lần chạy đầu tiên, script sẽ:
1. tạo môi trường Python riêng và cài thư viện;
2. cài thư viện Node và build giao diện (mất khoảng 1–3 phút);
3. mở trình duyệt tại **http://127.0.0.1:8765**.

Các lần sau ứng dụng khởi động chỉ trong vài giây. **Đóng cửa sổ dòng lệnh để tắt ứng dụng.**

---

## 3. Lưu ý khi đồng bộ qua OneDrive

- Dữ liệu nằm trong `data/chembank.db` (database) và `data/images/` (ảnh).
- SQLite được cấu hình `journal_mode=DELETE` + `synchronous=FULL`, nên không sinh file `.wal/.shm`, tránh xung đột khi đồng bộ.
- **Không mở ChemBank Studio trên 2 máy cùng lúc.** Tắt ứng dụng trên máy này và đợi OneDrive đồng bộ xong rồi mới mở trên máy kia.
- Môi trường Python được đặt **ngoài** thư mục OneDrive, nên không bị đồng bộ.
- API key AI (trang *Cài đặt AI*) nằm trong `data/chembank.db`, nên cũng được đồng bộ sang máy kia. Muốn gỡ key, bấm nút thùng rác cạnh ô key.
- Thư mục `frontend/node_modules` rất nặng. Bạn có thể loại nó khỏi OneDrive, hoặc xóa nó sau khi build: giao diện đã build nằm ở `frontend/dist`. Script tự cài lại khi cần.

## 4. Soạn công thức

| Muốn viết | Gõ |
|---|---|
| Công thức trong dòng | `$\Delta_r H^\circ_{298} = -890{,}2$ kJ` |
| Công thức riêng dòng | `$$K_C = \dfrac{[NH_3]^2}{[N_2][H_2]^3}$$` |
| Phương trình hóa học | `$\ce{N2 + 3H2 <=> 2NH3}$` hoặc `\ce{H2SO4}` |
| Ion | `$\ce{MnO4^-}$`, `$\ce{Fe^3+}$` |

## 5. Soạn file Word để import

```
PHẦN I. TRẮC NGHIỆM NHIỀU LỰA CHỌN
[Mức độ: Thông hiểu] [Loại: Lý thuyết] [Dạng: Tính chất của sulfuric acid] [Mã nhánh: H11-C02-B08]
Câu 1. Kim loại nào sau đây KHÔNG tan trong dung dịch $\ce{H2SO4}$ loãng?
A. Fe      B. Zn      C. Cu      D. Mg
Đáp án: C
Lời giải: Cu đứng sau H trong dãy hoạt động hóa học.
```

- **Tách câu**: theo `Câu 1.`, `Câu 2:`… hoặc thẻ `[ID: H10-C01-B01-D01-LT-0001]` (giữ nguyên ID này khi import).
- **Phần**: tiêu đề `PHẦN I/II/III/IV` lần lượt cho Nhiều lựa chọn / Đúng-Sai / Trả lời ngắn / Tự luận.
- **Phương án**:
  - `A. B. C. D.` viết cùng dòng (cách nhau bằng tab), mỗi phương án một dòng, hoặc đặt trong bảng.
  - Mệnh đề Đúng/Sai viết dạng `a) b) c) d)`.
- **Đáp án**:
  - dòng `Đáp án: B` hoặc `Đáp án: a) Đ b) S c) Đ d) S`;
  - hoặc **tô đỏ / in đậm / gạch chân** phương án đúng (ứng dụng sẽ nhắc bạn kiểm tra lại).
- **Lời giải**: đặt sau `Lời giải:`, `Hướng dẫn giải:` hoặc `Hướng dẫn chấm:`.
- **Công thức**: gõ LaTeX (`$…$`, `\ce{…}`). Công thức Equation của Word chưa được hỗ trợ, ứng dụng sẽ cảnh báo khi gặp.
- **Ảnh**: ảnh chèn trong Word được trích ra và gắn đúng vị trí.
- File `.doc` (Word cũ): mở bằng Word và *Save As* `.docx` trước.

## 6. Mẹo sử dụng

- **Bốc câu theo ID**: trong tab *Giỏ đề thi*, bấm **Nhập nhanh theo ID**, dán ví dụ `H10-C01-B01-D01-LT-0001, HSG-PC-D01-LT-0001`, bấm *Kiểm tra* rồi *Nạp vào giỏ*.
- **Viết công thức hóa học để xuất Word đẹp**: dùng `\ce{...}`, ví dụ `$\ce{Fe2(SO4)3}$`, `$\ce{SO4^2-}$`, `$\ce{2KMnO4 ->[t^\circ] K2MnO4 + MnO2 + O2 ^}$`. Lưu ý: điện tích nhiều đơn vị viết `Fe^3+`, vì `Fe3+` được hiểu là Fe₃⁺. Nếu có công thức không chuyển được, file zip sẽ kèm `CANH_BAO.txt`.
- **Header đề thi**: tên Sở/Trường nhập một lần sẽ được tự điền cho các đề sau.
- **Tìm nhanh theo ID**: gõ một phần mã vào ô tìm kiếm, ví dụ `H11-C01`, để lọc mọi câu thuộc chương đó.
- **Thêm câu đúng nhánh**: chọn một nhánh LT/BT ở cột trái rồi bấm *Thêm câu hỏi*. Nhánh sẽ được điền sẵn.
- **Đổi mã nhánh**: khi sửa mã viết tắt, bạn có thể chọn cập nhật lại Smart ID của các câu trong nhánh hoặc giữ nguyên ID cũ.

## 7. Sao lưu và khôi phục

- **Cách khuyên dùng:** vào **Quản trị › Xuất & Sao lưu** › **Tải bản sao lưu**. Bạn sẽ nhận file `ChemBank_Backup_YYYY-MM-DD.zip` (CSDL + toàn bộ ảnh). Ứng dụng vẫn chạy bình thường trong lúc sao lưu. Nên cất file này ra ổ khác hoặc USB, không chỉ để trong OneDrive.
- **Khôi phục:** **Khôi phục từ file…** › chọn file `.zip`. Toàn bộ dữ liệu hiện tại sẽ bị thay thế. Trước khi thay, ứng dụng tự lưu trạng thái cũ vào `data/backups/Truoc_khoi_phuc_*.zip` (giữ 3 bản gần nhất).
- Cách thủ công: tắt ứng dụng, sau đó sao chép cả thư mục `data/`.
- Nạp lại dữ liệu mẫu từ đầu (**xóa toàn bộ dữ liệu**): chạy lệnh dưới đây trong thư mục dự án. Trên Windows, đường dẫn Python là `%LOCALAPPDATA%\ChemBankStudio\venv-win\Scripts\python.exe`.
  ```
  <python của venv> -m backend.seed --reset
  ```

## 8. Dành cho nhà phát triển

Xem [CLAUDE.md](CLAUDE.md) để biết kiến trúc, schema, API và quy ước code. Lịch sử các lần nâng cấp: [CHANGELOG.md](CHANGELOG.md).

### Bộ cài đặt Desktop (.exe / .dmg)

Có thể đóng gói thành ứng dụng cài đặt bình thường (máy người dùng **không cần** Python/Node.js): nháy đúp
`build_installer_windows.bat` (Windows) hoặc `build_installer_mac.command` (macOS). Kết quả nằm trong `desktop/dist/`:
`ChemBank-Studio-Setup.exe`, `ChemBank-Studio-Portable.exe`, `ChemBank-Studio.dmg`. Hướng dẫn chi tiết, kể cả cách mở
ứng dụng khi Windows SmartScreen / macOS Gatekeeper cảnh báo: [BUILD_INSTALLER.md](BUILD_INSTALLER.md).

### Thư mục dữ liệu & chế độ Desktop

- Nút **bánh răng** (góc trên bên phải) mở trang **Cài đặt hệ thống**: xem nơi đang lưu CSDL, ảnh, file xuất và **đổi
  thư mục dữ liệu** (VD một thư mục trong OneDrive). Có 3 cách: *dùng dữ liệu có sẵn* trong thư mục đó, *chép dữ liệu hiện
  tại sang*, hoặc *bắt đầu ngân hàng mới*. Ứng dụng không bao giờ ghi đè một `chembank.db` đã có.
- Thiết lập được lưu trong `app_config.json` ở `%APPDATA%\ChemBankStudio` (Windows) hoặc
  `~/Library/Application Support/ChemBankStudio` (macOS), **nằm ngoài** thư mục ứng dụng.
- Khi chạy bằng `start_windows.bat` / `start_mac.command` như hiện nay, dữ liệu mặc định vẫn ở `data/` cạnh mã nguồn; đổi
  thư mục xong cần **đóng cửa sổ đen rồi mở lại**.
- Chạy thử chế độ Desktop từ mã nguồn (cần build giao diện trước bằng `cd frontend && npm run build`):
  `python chembank_desktop.py`. Ứng dụng dùng cổng 8000 (bận thì tự chọn cổng khác), tự mở trình duyệt khi máy chủ sẵn
  sàng, tự khởi động lại khi đổi thư mục dữ liệu. Lần đầu sẽ hỏi nơi lưu dữ liệu (mặc định `Documents\ChemBankStudio_Data`); muốn dùng tiếp ngân hàng hiện có thì
  chọn thư mục `data` của dự án (máy sẽ nhận ra dữ liệu có sẵn).

## 9. Quay lại phiên bản mã nguồn cũ (khi bản nâng cấp bị lỗi)

Mã nguồn được quản lý bằng **Git**. Mỗi lần nâng cấp đều có một mốc lưu lại; mốc ổn định đầu tiên là `v1.0-stable`.

### Các mốc đã lưu (cũ → mới)

Tất cả mốc đều có trên GitHub (kho Private, cần đăng nhập): xem danh sách ở
[Tags](https://github.com/huynhkimbaotruc/Chembank-studio/tags), bộ cài ở
[Releases](https://github.com/huynhkimbaotruc/Chembank-studio/releases). Cột **Mã nguồn** mở toàn bộ mã tại mốc đó; cột
**Thay đổi** so sánh với mốc liền trước (file nào đổi, đổi gì).

| Mốc | Ngày | Nội dung | Mã nguồn | Thay đổi |
|---|---|---|---|---|
| `v1.0-stable` (= `checkpoint-before-desktop-packaging`) | 04/12/2026 | Bản web đủ 5 giai đoạn, chạy bằng `start_windows.bat` / `start_mac.command` | [xem](https://github.com/huynhkimbaotruc/Chembank-studio/tree/v1.0-stable) | — |
| `backup-before-desktop-installer` | 04/12/2026 | + chọn thư mục dữ liệu, trang Cài đặt hệ thống, chế độ Desktop chạy 1 cổng | [xem](https://github.com/huynhkimbaotruc/Chembank-studio/tree/backup-before-desktop-installer) | [so sánh](https://github.com/huynhkimbaotruc/Chembank-studio/compare/v1.0-stable...backup-before-desktop-installer) |
| `backup-before-github-actions` | 04/12/2026 | + bộ cài Desktop (PyInstaller + Electron, icon, script build 1-click) | [xem](https://github.com/huynhkimbaotruc/Chembank-studio/tree/backup-before-github-actions) | [so sánh](https://github.com/huynhkimbaotruc/Chembank-studio/compare/backup-before-desktop-installer...backup-before-github-actions) |
| `v1.1.0` | 04/12/2026 | + GitHub Actions tự build `.exe` + `.dmg`; Release đầu tiên ([tải bộ cài](https://github.com/huynhkimbaotruc/Chembank-studio/releases/tag/v1.1.0)) | [xem](https://github.com/huynhkimbaotruc/Chembank-studio/tree/v1.1.0) | [so sánh](https://github.com/huynhkimbaotruc/Chembank-studio/compare/backup-before-github-actions...v1.1.0) |
| `v1.1-stable` | 04/12/2026 | = `v1.1.0` + nhật ký tiến trình; **bản ổn định nên quay về** khi nâng cấp sau bị lỗi | [xem](https://github.com/huynhkimbaotruc/Chembank-studio/tree/v1.1-stable) | [so sánh](https://github.com/huynhkimbaotruc/Chembank-studio/compare/v1.1.0...v1.1-stable) |

Quy ước tên mốc: `vX.Y.Z` = phiên bản phát hành (tự tạo bộ cài trên GitHub) · `vX.Y-stable` = mốc đã xác nhận ổn định ·
`backup-before-<việc>` / `checkpoint-before-<việc>` = trạng thái ngay trước một lần nâng cấp. Chi tiết kỹ thuật từng mốc:
[CLAUDE.md](CLAUDE.md), mục 16; nội dung thay đổi: [CHANGELOG.md](CHANGELOG.md).

### Cài Git và quay lại một mốc

Cần cài Git một lần trên mỗi máy:
- **Windows**: tải tại https://git-scm.com/download/win và để mặc định mọi lựa chọn.
- **macOS**: mở Terminal, chạy `xcode-select --install`.

Cách quay lại:
1. Đóng cửa sổ ChemBank Studio đang chạy.
2. Mở cửa sổ lệnh **trong thư mục dự án**:
   - Windows: bấm vào thanh địa chỉ của File Explorer, gõ `cmd` rồi Enter.
   - macOS: mở Terminal, gõ `cd ` rồi kéo thư mục dự án vào cửa sổ, Enter.
3. Chạy lệnh:
   - Windows: `py restore_checkpoint.py`
   - macOS: `python3 restore_checkpoint.py`
4. Script hiện danh sách các mốc kèm ngày giờ và mô tả. ★ là mốc có tên, ▶ là phiên bản đang dùng. Gõ **số thứ tự** của mốc muốn quay về rồi gõ `c` để xác nhận.
5. Chạy lại `start_windows.bat` / `start_mac.command`. Giao diện sẽ tự build lại.

An toàn:
- Script **không** xóa lịch sử. Trước khi quay về, nó tự lưu trạng thái hiện tại thành mốc `backup-before-restore-<ngày giờ>`. Muốn quay lại như cũ thì chạy lại script và chọn mốc đó.
- Script **không** chạm vào dữ liệu trong `data/`: câu hỏi, đề thi, ảnh, gói lưu trữ và bản sao lưu được giữ nguyên.
- Script chỉ quay lại **mã nguồn**. Để quay lại **dữ liệu** câu hỏi, dùng *Quản trị › Xuất & Sao lưu › Khôi phục* (mục 7).
- Không chạy script cùng lúc trên hai máy. Đợi OneDrive đồng bộ xong rồi mới dùng ở máy kia.

Tùy chọn khác:
- `py restore_checkpoint.py --list`: chỉ xem danh sách mốc.
- `--all`: hiện mọi commit.
- `--to v1.0-stable`: quay thẳng về một mốc theo tên.

```bash
# Backend (hot reload)
python -m uvicorn backend.main:app --reload --port 8765
# Frontend (hot reload) – http://localhost:5173
cd frontend && npm install && npm run dev
```
