# CLAUDE.md — ChemBank Studio

Tài liệu kỹ thuật cho các phiên phát triển/nâng cấp sau. **Đọc file này trước khi sửa code.**

## 0. QUY TẮC QUẢN LÝ PHIÊN BẢN & AN TOÀN MÃ NGUỒN (bắt buộc mọi phiên)

Dự án dùng Git (nhánh chính `main`, remote `origin` trên GitHub). Nhật ký thay đổi: `CHANGELOG.md`. **Bảng các mốc, trạng thái hiện tại và cách quay lại: mục 16** (đọc trước khi nâng cấp, cập nhật sau mỗi lần nâng cấp).

1. **Trước khi sửa lớn / nâng cấp tính năng** (nhiều file, đổi schema, refactor, tính năng mới):
   - Chạy `git status`. Nếu có thay đổi chưa lưu: commit chúng trước (`chore: Luu trang thai truoc khi <viec sap lam>`), hoặc nếu là thay đổi dở dang không rõ nguồn gốc thì hỏi người dùng trước khi commit.
   - Tạo tag mốc an toàn trỏ vào trạng thái hiện tại: `git tag -a backup-before-<ten-tinh-nang> -m "<mô tả tiếng Việt>"` (tên không dấu, chữ thường, nối bằng `-`, VD `backup-before-import-excel`). Nếu tên đã tồn tại thì thêm ngày `-YYYYMMDD`.
   - Sửa nhỏ (1 lỗi chính tả, 1 dòng CSS) không cần tag, nhưng vẫn commit sau khi xong.
2. **Sau khi sửa xong và đã kiểm tra không lỗi** (typecheck/build frontend, chạy thử backend/API liên quan):
   - Thêm một mục vào `CHANGELOG.md` dưới `## [Chưa phát hành]` (nhóm Thêm / Thay đổi / Sửa lỗi…, ghi ngày `YYYY-MM-DD`). Khi người dùng xác nhận ổn định thì đổi thành số phiên bản + tag `vX.Y-stable`.
   - `git add` đúng các file đã sửa rồi `git commit` với thông điệp tiếng Việt rõ ràng: dòng đầu `<loai>: <tóm tắt>` (`feat` / `fix` / `refactor` / `docs` / `chore`), thân commit liệt kê các file đã sửa và lý do. Không commit khi kiểm tra còn lỗi; khi đó báo người dùng.
   - Không `git push` lên máy chủ nào khi người dùng chưa yêu cầu (hiện dự án chỉ có kho cục bộ).
3. **Tuyệt đối không động tới dữ liệu trong `data/`** khi thao tác Git: `data/chembank.db`, `data/images/`, `data/archives/`, `data/backups/`, `data/trash/` nằm trong `.gitignore` và phải giữ nguyên. Cấm dùng `git clean -x`/`-X`, `git clean -fdx`, `git rm` lên `data/`, hay `git stash --all/--include-untracked` (sẽ cuốn cả dữ liệu). Không `git reset --hard`, `git push --force`, xóa tag/nhánh khi người dùng chưa đồng ý rõ ràng.
4. Quay lại mốc cũ: dùng `restore_checkpoint.py` (tạo tag `backup-before-restore-<thời gian>` rồi tạo commit mới đưa mã nguồn về đúng mốc, không xóa lịch sử, không chạm `data/`). Nếu phiên bản cũ có schema CSDL khác, migration chỉ THÊM cột nên mã mới hơn vẫn đọc được; mã cũ hơn bỏ qua cột thừa.
5. Thư mục dự án đồng bộ qua OneDrive giữa Windows và macOS: không thao tác Git đồng thời trên hai máy; đợi OneDrive đồng bộ xong thư mục `.git` rồi mới làm tiếp ở máy kia.

## 1. Tổng quan

ChemBank Studio là ứng dụng web chạy cục bộ (localhost), dùng để quản lý ngân hàng câu hỏi Hóa học THPT và soạn đề thi.
- Một tiến trình duy nhất: FastAPI phục vụ cả API (`/api/*`), ảnh (`/images/*`) và bản build React (`/`).
- Dữ liệu nằm trong `data/` (SQLite + ảnh). Thư mục dự án thường được đồng bộ qua **OneDrive giữa Windows và macOS**.
- **Giai đoạn 1**: cây phân loại 5 cấp, Smart ID, CRUD câu hỏi, tìm kiếm và lọc, giỏ đề và lưu đề, theme sáng/tối.
- **Bộ cài Desktop**: backend PyInstaller + vỏ Electron, bộ cài NSIS/Portable/dmg bằng electron-builder (xem mục 15, `BUILD_INSTALLER.md`).
- **Chuẩn bị Desktop** (sau `v1.0-stable`): thư mục dữ liệu cấu hình được (`app_config.json` ngoài thư mục cài đặt), launcher `backend/desktop.py` phục vụ API + giao diện trên 1 cổng, trang "Cài đặt hệ thống" (xem mục 14).
- **Giai đoạn 5** ( `APP_VERSION = 5.0.0`, khai báo ở `config.py`): trang Quản trị — thống kê, tối ưu 1-click (nén ảnh, dọn ảnh rác, chống phân mảnh CSDL + tìm kiếm FTS5), lưu trữ phân tách, xuất Excel/Word chuyên đề, sao lưu & khôi phục toàn hệ thống (xem mục 13).
- **Giai đoạn 4** (`4.0.0`): trợ lý AI sinh câu tương tự (Claude/Gemini), trang Cài đặt AI, bảng `settings` (xem mục 12).
- **Giai đoạn 3** (`3.0.0`): 3 cách tạo đề (tick chọn, nhập theo ID, sinh theo ma trận + đổi câu tương đương), trộn mã đề theo cấu trúc THPT 2025, xuất Word có công thức Equation gốc (OMML) (xem mục 11).
- **Giai đoạn 2** (`2.0.0`): trình soạn thảo chia đôi màn hình có xem trước trực tiếp, thanh công cụ Hóa học, dán/kéo thả ảnh (nén, đặt tên theo Smart ID), kiểm tra dạng thức, import hàng loạt từ `.docx`/`.json` (xem mục 10).

## 2. Stack

| Lớp | Công nghệ |
|---|---|
| Frontend | React 18, Vite 5, TypeScript (strict), Tailwind CSS 3 (`darkMode: 'class'`), lucide-react, KaTeX + mhchem (`\ce{}`), dnd-kit |
| Backend | Python 3.10+, FastAPI, SQLAlchemy 2.0 (typed `Mapped[]`), Pydantic v2, SQLite, python-docx (đọc/ghi Word), Pillow (nén ảnh, vẽ ảnh file mẫu), latex2mathml + mathml2omml (LaTeX → Equation Word), `anthropic` 2.x (Claude), `google-genai` 3.x (Gemini), openpyxl (xuất Excel) |

## 3. Cấu trúc thư mục

```
ChemBank_Studio/
├── CLAUDE.md                 ← file này
├── README.md                 ← hướng dẫn cho người dùng cuối
├── CHANGELOG.md              ← nhật ký nâng cấp (xem mục 0)
├── restore_checkpoint.py     ← quay mã nguồn về một mốc Git (chỉ dùng thư viện chuẩn)
├── chembank_desktop.py       ← launcher Desktop chạy thử từ mã nguồn → backend.desktop.main (mục 14)
├── chembank_backend.py       ← điểm vào backend đóng gói (PyInstaller) cho vỏ Electron (mục 15)
├── chembank_backend.spec     ← cấu hình PyInstaller (onedir, không console)
├── build_installer.ps1 / build_installer_windows.bat / build_installer_mac.command ← build bộ cài 1-click
├── BUILD_INSTALLER.md        ← hướng dẫn đóng gói + SmartScreen/Gatekeeper + GitHub Actions
├── .github/workflows/build-desktop.yml ← CI: build .exe + .dmg song song, đính kèm GitHub Release (mục 15)
├── desktop/                  ← vỏ Electron: app/ (main.js, preload.js, splash.html, assets/), build/ (icon.ico/.icns/.png), tools/make_icon.py, package.json (electron-builder)
├── build/                    ← (gitignore) đầu ra PyInstaller; desktop/dist/ = bộ cài
├── .gitignore / .gitattributes ← bỏ qua data/ động, node_modules, dist; CRLF cho .bat, LF cho .command
├── start_windows.bat         ← chạy 1-click (Windows)
├── start_mac.command         ← chạy 1-click (macOS)
├── data/
│   ├── chembank.db           ← SQLite (tự tạo + seed khi chạy lần đầu)
│   ├── images/               ← ảnh câu hỏi: <SMARTID>_<n>.ext (chính thức) | tmp_<uuid>.ext (chưa gắn câu)
│   ├── samples/              ← sample_import.docx / .json (tự tạo khi khởi động)
│   ├── trash/images/         ← GĐ5: ảnh rác chờ xóa hẳn (khôi phục được)
│   ├── archives/             ← GĐ5: gói lưu trữ phân tách LuuTru_*.zip
│   └── backups/              ← GĐ5: Truoc_khoi_phuc_*.zip (tự tạo trước khi khôi phục, giữ 3 bản)
├── backend/                  ← package Python `backend` (chạy từ thư mục gốc)
│   ├── main.py               ← FastAPI app, lifespan (prepare_database + seed), mount static, /api/health
│   ├── config.py             ← đường dẫn (DATA_DIR, DB_PATH, IMAGES_DIR, EXPORTS_DIR, FRONTEND_DIST), hằng số
│   ├── app_paths.py          ← (Desktop) thư mục cấu hình, app_config.json, chọn DATA_DIR (không import backend khác)
│   ├── runtime.py            ← (Desktop) restart_hook / shutdown_hook do launcher đặt, port()
│   ├── desktop.py            ← (Desktop) launcher + tiến trình máy chủ `--serve` (mục 14)
│   ├── database.py           ← engine + PRAGMA + hàm SQL vn_lower() + get_db()
│   ├── requirements.txt
│   ├── models/               ← ORM: taxonomy.py, question.py, exam.py, setting.py
│   ├── schemas/              ← Pydantic I/O: taxonomy.py, question.py, exam.py, imports.py, ai.py, admin.py, system.py
│   ├── routers/              ← HTTP mỏng: taxonomy.py, questions.py, exams.py, images.py, imports.py, ai.py, admin.py, system.py
│   ├── services/             ← NGHIỆP VỤ: taxonomy_service, smart_id_service, question_service, exam_service, image_service, import_service, settings_service, ai_service,
│   │                           GĐ5: stats_service, maintenance_service, jobs (tác vụ nền), export_service, archive_service, backup_service
│   │                           Desktop: system_service (thư mục dữ liệu, hộp thoại chọn thư mục, restart)
│   ├── parsers/              ← dữ liệu thô → cấu trúc: id_list.py, common.py, docx_parser.py, json_parser.py
│   ├── migrations.py         ← prepare_database(): create_all + thêm cột + chỉ mục + search_text + FTS5 (lifespan & sau khôi phục)
│   ├── exporters/            ← text_exporter.py, docx_exporter.py, omml.py (LaTeX→OMML), mhchem.py (\ce→LaTeX), xlsx_exporter.py, book_exporter.py (GĐ5)
│   └── seed/                 ← curriculum.py (khung KNTT + HSG), seed_data.py (12 câu mẫu), samples.py (file import mẫu), __main__.py (CLI)
└── frontend/
    ├── index.html            ← script áp theme trước render (tránh nháy)
    ├── vite.config.ts        ← dev proxy /api, /images → 127.0.0.1:8765
    ├── tailwind.config.js    ← màu: ivory (#FAF9F6), ink (#0F172A / card #1E293B / line #334155), brand
    └── src/
        ├── main.tsx          ← Providers: Theme → Toast → Cart; import KaTeX css + mhchem
        ├── App.tsx           ← chuyển trang bằng state (workspace | exams), không dùng router
        ├── index.css         ← lớp tiện ích: .card .panel .input .btn-* .chip .badge .smart-id .math-text
        ├── types/index.ts    ← kiểu dữ liệu, khớp 1-1 với backend/schemas
        ├── api/              ← client.ts (request + ApiError), taxonomy.ts, questions.ts, exams.ts, images.ts, ai.ts, admin.ts (+ waitJob, downloadDirect, formatBytes), system.ts (+ restartAndWait)
        ├── context/          ← ThemeContext, ToastContext, CartContext (giỏ đề lưu localStorage)
        ├── lib/              ← constants.ts (nhãn/màu), tree.ts (thao tác cây), utils.ts, desktop.ts (cầu nối Electron)
        ├── components/
        │   ├── common/       ← MathText (KaTeX), Modal, CopyButton, Badges, CollapsedRail
        │   ├── layout/       ← Header (logo, nav, nút theme)
        │   ├── tree/         ← TaxonomyTree (dnd-kit, mỗi nhóm anh em là 1 DndContext), NodeFormModal
        │   ├── questions/    ← QuestionFilters, QuestionCard, QuestionBody, QuestionEditor
        │   ├── editor/       ← FieldContext, SmartField, ChemToolbar, TreePathSelect, QuestionPreview (GĐ2)
        │   ├── detail/       ← QuestionDetailPanel
        │   ├── cart/         ← ExamCartPanel, IdImportModal (nhập theo ID), MatrixModal (sinh đề theo ma trận)
        │   ├── exams/        ← ExamExportPanel (thiết lập header, nguyên tử khối, trộn đề, tải Word/zip)
        │   ├── ai/           ← AiSimilarModal (sinh câu tương tự, sửa tại chỗ, lưu vào ngân hàng)
        │   ├── admin/        ← Charts (thanh CSS), StatsSection, OptimizeSection, ArchiveSection, ExportSection (GĐ5)
        │   └── system/       ← DataFolderForm (chọn/kiểm tra/áp dụng thư mục dữ liệu), FirstRunModal (Desktop)
        └── pages/            ← WorkspacePage (3 cột), ImportPage, ExamsPage, AdminPage, AiSettingsPage, SystemSettingsPage
```

## 4. Database schema (SQLite)

PRAGMA bắt buộc (`database.py`, áp dụng cho mọi connection):
- `journal_mode=DELETE`: **không** dùng WAL, nên không sinh `.wal/.shm`, tránh xung đột OneDrive. **Không được đổi sang WAL.**
- `synchronous=FULL`, `foreign_keys=ON`.
- Có đăng ký hàm `vn_lower(text)` (lower Unicode) để tìm kiếm tiếng Việt không phân biệt hoa thường.

### `taxonomy_nodes`
| cột | kiểu | ghi chú |
|---|---|---|
| id | INTEGER PK | |
| parent_id | INTEGER FK → taxonomy_nodes.id, ON DELETE CASCADE | NULL = gốc |
| level | INTEGER | 1..5 (1 Khối/Chuyên đề, 2 Chương, 3 Bài, 4 Dạng, 5 LT/BT) |
| name | VARCHAR(255) | |
| code | VARCHAR(32) | mã viết tắt `[A-Z0-9]{1,16}`, duy nhất trong cùng cha |
| kind | VARCHAR(2) NULL | 'LT' / 'BT' nếu là nút phân loại |
| sort_order | INTEGER | thứ tự giữa anh em |
| created_at | DATETIME | |

Độ sâu không bắt buộc đủ 5 cấp. Ví dụ nhánh HSG chỉ có 4 cấp: `HSG › DH › D02 › BT`.

### `questions`
| cột | kiểu | ghi chú |
|---|---|---|
| id | INTEGER PK | |
| smart_id | VARCHAR(64) UNIQUE | VD `H11-C02-B03-D01-LT-0001` |
| seq | INTEGER | STT (4 chữ số khi in) |
| node_id | FK → taxonomy_nodes.id ON DELETE RESTRICT | service xóa câu hỏi trước khi xóa nhánh |
| qtype | 'MCQ' \| 'TF' \| 'SHORT' \| 'ESSAY' | |
| level | 'NB' \| 'TH' \| 'VD' \| 'VDC' | |
| category | 'LT' \| 'BT' | lấy theo `kind` của nút gần nhất, nếu không có thì theo người dùng chọn |
| content, answer, solution | TEXT | chứa LaTeX: `$..$`, `$$..$$`, `\ce{..}` |
| options | JSON | `[{label, content, is_true?}]`. MCQ: A–D, `answer`='A'..; TF: a–d có `is_true` |
| images | JSON | danh sách tên file trong `data/images` |
| tags, source | VARCHAR | |
| search_text | TEXT NOT NULL DEFAULT '' | GĐ5: lower Unicode của smart_id + content + phương án + solution + tags; tính bằng sự kiện ORM `before_insert/before_update` (`models/question.py::build_search_text`). Cập nhật bằng Core `update()` thì phải tự tính |
| created_at, updated_at | DATETIME (UTC) | |

**Chỉ mục & tìm kiếm toàn văn (GĐ5, `migrations.py`)**: `INDEXES` = các chỉ mục ghép (node/category/level/qtype, created_at, exam_questions…) tạo bằng `CREATE INDEX IF NOT EXISTS`. `questions_fts` = bảng ảo FTS5 `tokenize='trigram'`, dạng external content (`content='questions'`, `content_rowid='id'`) trên `search_text`, đồng bộ bằng 3 trigger `questions_fts_ai/ad/au`. `migrations.FTS_READY` = False nếu SQLite không có FTS5 (khi đó tìm bằng LIKE trên `search_text`). Không tạo file phụ: FTS nằm trong chính `chembank.db`.

### `exams` / `exam_questions` / `exam_variants`
- `exams(id, title, description, settings JSON NULL, created_at)`: đề gốc. `settings` = `ExamSettings` (header Sở/Trường/Kỳ thi/Năm học/Môn/Thời gian, `show_atomic_masses`, `atomic_masses`, `codes[]`, `shuffle_questions`, `shuffle_mcq_options`, `shuffle_tf_statements`). Giá trị thiếu lấy từ `config.DEFAULT_EXAM_SETTINGS` (`exam_service.settings_of`).
- `exam_questions(id, exam_id FK CASCADE, question_id FK CASCADE, position, points NULL)`
- `exam_variants(id, exam_id FK CASCADE, code VARCHAR(16), layout JSON, created_at)`, UNIQUE(exam_id, code). `layout = [{part 1..4, number (đánh lại từ 1 trong mỗi phần), question_id, order: [nhãn gốc theo thứ tự mới], answer}]`. MCQ: `answer` là nhãn MỚI; TF: chuỗi `"ĐSĐS"` theo thứ tự mới.
- **"Đã dùng: X lần"** = số đề gốc khác nhau chứa câu hỏi (tính động từ `exam_questions`, không lưu cột). Lưu đề = +1 cho mỗi câu và ghi lịch sử; trộn ra nhiều mã đề từ cùng đề gốc **không** cộng thêm.

### `settings` (GĐ4)
| cột | kiểu | ghi chú |
|---|---|---|
| key | VARCHAR(64) PK | `ai.provider`, `ai.claude_model`, `ai.gemini_model`, `ai.anthropic_key`, `ai.gemini_key` |
| value | TEXT | văn bản thuần (key API **không mã hóa**; API chỉ trả `*_key_set` + 4 ký tự cuối) |
| updated_at | DATETIME | |

**Migration**: `backend/migrations.py` (`COLUMNS = [(bảng, cột, kiểu)]`), chạy trong `lifespan` sau `create_all`. Mỗi cột được kiểm tra bằng `PRAGMA table_info` rồi `ALTER TABLE ADD COLUMN`. Bảng mới vẫn do `create_all` tạo. Thêm cột mới = thêm 1 dòng vào `COLUMNS`.

## 5. Smart Question ID

- Định dạng: `<mã các cấp nối bằng '-'>-<STT 4 chữ số>`, VD `H10-C01-B01-D01-LT-0001`, `HSG-DH-D02-BT-0015`.
- Cấp tự động (`smart_id_service.next_smart_id`): STT = max(seq của câu cùng node) + 1, bỏ qua các ID đã tồn tại.
- Tùy chỉnh: client gửi `smart_id`. Chỉ cho phép `[A-Z0-9-]` và phải là duy nhất. `seq` lấy từ cụm số cuối.
- Khi sửa câu hỏi và đổi node mà không gửi `smart_id`: ID được cấp lại theo node mới.
- Khi đổi `code` của nhánh với `update_smart_ids=true`: chỉ những câu có ID đúng dạng tự động cũ (`<prefix cũ>-<seq>`) mới đổi, ID tùy chỉnh giữ nguyên. Việc đổi chạy 2 pha (gán ID tạm rồi mới gán ID mới) để tránh vi phạm ràng buộc UNIQUE.
- Phân tích danh sách ID: `parsers/id_list.parse_id_list` tách theo dấu phẩy, chấm phẩy, khoảng trắng, xuống dòng; viết hoa và bỏ trùng.

## 6. Quy ước API (prefix `/api`)

| Method | Path | Mô tả |
|---|---|---|
| GET | `/health` | `{status, ready, app:"chembank-studio", version, db, data_dir, mode desktop\|source, frontend (có dist), pid, uptime}`. Trả lời được = migration + seed đã xong |
| GET | `/system/info` | `SystemInfo{version, mode, frozen, platform, data_dir, data_dir_source env\|config\|default, data_dir_warning, default_data_dir, configured_data_dir, restart_pending, config_path, needs_setup, env_override, can_restart, port, db_size}` |
| POST | `/system/inspect-folder` | `{path}` → `FolderInfo{path, exists, has_data, questions, db_size, is_current, problem}` (không ghi gì) |
| PUT | `/system/data-dir` | `{path, mode: use\|copy\|fresh}` → `DataDirOut{data_dir, mode, copied, restart_required, can_restart, env_override}`. 422 nếu `problem`, 409 nếu copy/fresh vào thư mục đã có `chembank.db` |
| POST | `/system/pick-folder` | `{initial?}` → `{path\|null}` (hộp thoại HĐH trên máy chủ; 501 nếu không hỗ trợ) |
| POST | `/system/restart`, `/system/shutdown` | chỉ khi chạy qua launcher Desktop (ngược lại 409) |
| GET | `/taxonomy/tree` | `{total_questions, nodes:[TreeNode{..., question_count (cả nhánh), path_code, children}]}` |
| POST | `/taxonomy` | `{parent_id, name, code, kind?}`. Báo lỗi 400 nếu vượt 5 cấp, 409 nếu trùng mã |
| PATCH | `/taxonomy/{id}` | `{name?, code?, kind?, update_smart_ids?}` |
| DELETE | `/taxonomy/{id}?force=bool` | trả 409 `{message, question_count}` nếu nhánh còn câu hỏi mà không có `force` |
| POST | `/taxonomy/reorder` | `{parent_id, ordered_ids}` (chỉ sắp xếp các nút cùng cha) |
| GET | `/taxonomy/{id}/next-smart-id` | `{prefix, seq, smart_id, category}` |
| GET | `/questions` | query: `q, node_id (bao gồm cả nhánh con), levels*, qtypes*, categories*, usage=used\|unused, sort=smart_id\|newest\|usage, page, page_size≤200` |
| GET/POST/PUT/DELETE | `/questions[/{id}]` | trả `QuestionDetail` (có `usage_history`) |
| POST | `/questions/resolve-ids` | `{text}` → `{found[], missing[]}` |
| GET/POST/DELETE | `/exams[/{id}]` | POST `{title, description, question_ids[]}` |
| GET | `/exams/{id}/export.txt?with_answer=` | văn bản thuần, nhóm theo phần I–IV |
| PUT | `/exams/{id}/settings` | `ExamSettings` → `ExamDetail` (có `settings`, `variants[]`) |
| POST | `/exams/{id}/shuffle` | `{settings, seed?}`: lưu thiết lập + trộn lại toàn bộ mã đề (thay mã cũ). Mã đề `[A-Za-z0-9]{1,8}`, tối đa 24 → 422 nếu sai |
| GET | `/exams/{id}/export.docx?code=` | `code` = mã đề \| `goc` (mặc định) \| `dap-an`. 404 nếu mã chưa trộn |
| GET | `/exams/{id}/export.zip` | đề gốc + từng mã đề + `Dap_an_va_HDG.docx` (+ `CANH_BAO.txt` nếu có công thức/ảnh không chuyển được) |
| POST | `/exams/matrix/availability` | `{rows[], exclude_ids}` → `{available[]}` |
| POST | `/exams/matrix/generate` | `{rows: [{node_id, category?, level?, qtype?, count}], prefer_least_used, exclude_ids}` → `{questions[], rows[{index, requested, available, picked}]}` |
| POST | `/exams/swap` | `{question_id, exclude_ids, prefer_least_used}` → `QuestionOut`; 404 kèm thông báo nếu hết câu tương đương |
| POST | `/images` | multipart `file` (≤15 MB) → `{filename, url, warning}`. Ảnh được nén và lưu tên tạm `tmp_<uuid>.<ext>` |
| POST | `/import/parse` | multipart `file` (.docx/.json) → `{filename, items: ParsedItem[], warnings[]}`. Không ghi DB; ảnh nhúng được lưu thành `tmp_*` |
| POST | `/import/commit` | `{items: CommitItem[]}` → `{created[{key,id,smart_id}], errors[{key,message}]}`. Mỗi câu commit/rollback riêng |
| GET | `/import/samples`, `/import/samples/{name}` | liệt kê / tải file mẫu trong `data/samples/` |
| GET/PUT | `/ai/settings` | `AiSettingsOut{provider, claude_model, gemini_model, anthropic_key_set, anthropic_key_hint, gemini_key_set, gemini_key_hint, claude_models[], gemini_models[]}`. PUT `AiSettingsIn` (trường `None` = giữ nguyên; key `""` = xóa) |
| POST | `/ai/test` | `{provider}` → `{ok, message}` (Claude: `models.retrieve`, Gemini: `models.get`) |
| POST | `/ai/generate-similar` | `{question_id, count 1..5, mode: equivalent\|harder\|convert\|custom, target_qtype?, instructions?, provider?}` → `{provider, model, source_id, node_id, category, items: AiDraft[{qtype, level, content, options, answer, solution, warnings[]}]}`. **Không ghi DB**; 400 nếu chưa có key, 422 nếu yêu cầu sai |

**Quản trị (GĐ5, prefix `/api/admin`)** — xem mục 13:

| Method | Path | Mô tả |
|---|---|---|
| GET | `/admin/stats` | `AdminStats` (totals, grades→chapters, by_level/qtype/category, level_category, usage{unused,once,two_three,four_plus,top[10]}, school_years, monthly (12 tháng liên tiếp), storage, db) |
| GET | `/admin/jobs/{id}` | `JobOut{id, kind, title, status running\|done\|error, done, total, message, result, error, elapsed}` |
| POST | `/admin/images/optimize` | `{dry_run, max_width 400..4000}` → `JobOut` (kind `images`; 409 nếu đang chạy) |
| GET | `/admin/images/orphans` | `{orphans[{name,size,mtime,temp}], total_size, missing[{name,smart_ids}], referenced}` |
| POST | `/admin/images/orphans/delete` | `{names}` → chuyển vào `data/trash/images` (kiểm tra lại tham chiếu) |
| POST | `/admin/trash/restore`, `/admin/trash/empty` | khôi phục / xóa vĩnh viễn thùng rác |
| POST | `/admin/db/optimize` | → `JobOut` (kind `db`) |
| GET | `/admin/export.xlsx?node_ids=` | lặp lại `node_ids`; bỏ trống = toàn bộ |
| GET | `/admin/export-book.docx?node_id=&with_ids=` | header `X-Export-Warnings` = số công thức/ảnh không chuyển được |
| GET | `/admin/backup` | `ChemBank_Backup_YYYY-MM-DD.zip` (FileResponse, file tạm xóa sau khi gửi) |
| POST | `/admin/restore` | multipart `file` → `RestoreResult`; 422 nếu gói sai/hỏng |
| GET | `/admin/backups`, `/admin/backups/{name}` | bản sao lưu tự động |
| GET | `/admin/archives`, `/admin/archives/preview?node_id=&school_year=` | danh sách gói / `{label, count, used}` |
| POST | `/admin/archives` | `ArchiveIn{node_id?, school_year? (YYYY-YYYY), remove, keep_used}` → `ArchiveCreateResult` |
| GET/DELETE | `/admin/archives/{name}` | tải / xóa gói |
| POST | `/admin/archives/{name}/restore`, `/admin/archives/import` (multipart) | nạp lại → `ArchiveImportResult` |

Cách xử lý ô tìm kiếm `q` (`question_service._apply_text_query`):
1. Nhiều token và tất cả đều có dạng ID: lọc các câu có `smart_id IN (...)`.
2. Một token có dạng ID: tìm theo tiền tố, `smart_id LIKE 'tok%'`.
3. Các trường hợp còn lại: mọi từ phải là chuỗi con của `search_text`. Các từ ≥ 3 ký tự gộp thành **một** biểu thức `questions_fts MATCH '"từ1" "từ2"'` (trigram = chuỗi con, không phân biệt hoa thường; dấu `"` được nhân đôi); từ ngắn hơn dùng `search_text LIKE '%từ%'` (autoescape). 10.000 câu: ~10 ms với từ khóa hiếm, ~70 ms khi hàng nghìn câu khớp.

Lỗi trả về theo dạng chuẩn của FastAPI: `{"detail": string | object}`. Frontend chuẩn hóa thành `ApiError` (`api/client.ts`).

## 7. Luồng dữ liệu frontend

- `WorkspacePage` giữ state chính gồm `tree`, `nodeId`, `filters`, `items`, `selectedId`, `rightTab` và các khóa refresh (`listKey`, `detailKey`).
- Sau khi thêm, sửa hoặc xóa: gọi `refreshAll()` để nạp lại danh sách, chi tiết và cây (cập nhật số đếm).
- Giỏ đề (`CartContext`) lưu bản sao `Question[]` trong `localStorage['chembank.cart.v1']`. Mỗi lần tải danh sách, `refreshItems()` cập nhật bản sao này (ví dụ số lần dùng). Bấm "Lưu đề" sẽ gọi `POST /exams` rồi làm trống giỏ.
- Theme lưu ở `localStorage['chembank.theme']`. Theme được áp bằng class `dark` trên `<html>`. KaTeX dùng `color: inherit` nên tự đổi màu theo theme.
- `MathText` render `$..$`, `$$..$$`, `\(..\)`, `\[..\]` và `\ce{..}` đứng riêng. Phần chữ thường được escape HTML trước khi gán vào `dangerouslySetInnerHTML`.

## 8. Chạy và phát triển

- Người dùng: `start_windows.bat` hoặc `start_mac.command` → http://127.0.0.1:8765.
- Python venv nằm **ngoài** thư mục dự án: `%LOCALAPPDATA%\ChemBankStudio\venv-win` hoặc `~/Library/Application Support/ChemBankStudio/venv-mac`.
- Script tự build lại frontend khi file trong `frontend/src` mới hơn `frontend/dist/index.html`. File đánh dấu `node_modules/.chembank-platform` cho biết node_modules được cài trên hệ điều hành nào. Nếu khác hệ điều hành hiện tại, script cài lại node_modules.
- Dev (hot reload), chạy 2 terminal từ thư mục gốc:
  - `python -m uvicorn backend.main:app --reload --port 8765`
  - `cd frontend && npm run dev` → http://localhost:5173
- Kiểm tra kiểu: `cd frontend && npm run typecheck`. Build: `npm run build` (gồm `tsc --noEmit`).
- Seed lại từ đầu (**xóa dữ liệu**): `python -m backend.seed --reset`.

## 9. Quy tắc khi nâng cấp

1. Nghiệp vụ đặt trong `services/`. Router chỉ khai báo route và gọi service.
2. Mọi thay đổi schema phải cập nhật cả `backend/schemas/*`, `frontend/src/types/index.ts` và mục 4 + 6 của file này.
3. Không bật WAL, không tạo file DB phụ trong `data/`.
4. Giữ UI theo phong cách tối giản: dùng các lớp `.card`, `.btn-*`, `.chip`, `.badge` trong `index.css`. Mỗi màu phải có biến thể `dark:`.
5. Lộ trình gợi ý cho giai đoạn sau: import Excel (đọc lại file do `xlsx_exporter` xuất) và chuyển OMML (Equation của Word) → LaTeX khi import (`parsers/`), xuất bảng ma trận/đặc tả đề ra Excel, lưu/tải nhiều mẫu ma trận theo tên, phiếu trả lời trắc nghiệm, sao lưu tự động theo lịch.
6. Thao tác dài (> vài giây) chạy bằng `services/jobs.py` (thread + client hỏi tiến độ), không chặn request. Sau `INSERT INTO questions_fts(questions_fts) VALUES('rebuild')` hoặc ghi đè file CSDL phải `engine.dispose()` để kết nối trong pool không giữ cache FTS5 cũ (đã gặp lỗi `fts5: corruption found` giả).

## 10. Giai đoạn 2: ảnh, kiểm tra dạng thức, import

### Vòng đời ảnh (`services/image_service.py`)
1. Upload / dán clipboard / trích từ Word → `optimize_image` (cạnh dài ≤ `IMAGE_MAX_SIDE`=2400; JPEG giữ JPEG q90, còn lại → PNG lossless; giữ bản gốc nếu bản nén không nhỏ hơn và không resize; EMF/WMF không chuyển được thì trả cảnh báo) → lưu `tmp_<uuid>.<ext>`.
2. Văn bản tham chiếu ảnh bằng `![](tên_file)` (`IMG_REF_RE`). `MathText` render thành `<img class="q-img" src="/images/...">`.
3. `question_service._commit_with_images`: khi tạo/sửa câu, mọi ảnh `tmp_*` trong `content`/`solution`/`options` được **sao** thành `<SMARTID>_<n>.<ext>`, thay tham chiếu, commit; chỉ xóa file tmp **sau** khi commit thành công (rollback thì xóa bản sao).
4. `cleanup_temp_images()` xóa ảnh tmp mồ côi > 48h khi khởi động.
- Cột `questions.images` vẫn giữ (danh sách file), nhưng nguồn chính là tham chiếu inline trong văn bản.

### Kiểm tra dạng thức (`question_service.validate_payload` → 422)
- MCQ: ≥ 2 phương án, `answer` phải là một nhãn có trong options.
- TF: đúng 4 mệnh đề.
- SHORT: `answer` không rỗng và ≤ `SHORT_ANSWER_MAX_LEN` (4) ký tự (theo phiếu trả lời THPT 2025).
- ESSAY: `solution` dùng làm hướng dẫn giải & thang điểm.

### Import (`parsers/` + `services/import_service.py`)
- `parsers/common.py`: `ParsedQuestion`, chuẩn hóa mức độ/loại/dạng thức (`norm_*` so khớp không dấu), `extract_tags` cho thẻ `[Mức độ:] [Loại:] [Dạng:] [Dạng thức:] [Mã nhánh:] [ID:] [Nguồn:] [Tags:]`, `finalize()` gán mặc định + sinh cảnh báo.
- `parsers/docx_parser.py`: duyệt body theo thứ tự (đoạn + bảng), mỗi ký tự kèm cờ định dạng (đậm/gạch chân/đỏ/highlight). Tách câu bằng `Câu n.` hoặc `[ID: ...]`; `PHẦN I–IV` gợi ý dạng thức; phương án A–D (nhiều trên một dòng, theo thứ tự) và a)–d); đáp án từ dòng `Đáp án:` hoặc từ định dạng (kèm cảnh báo); lời giải sau `Lời giải:`/`Hướng dẫn giải:`/`Hướng dẫn chấm:`. Ảnh qua `a:blip r:embed` và `v:imagedata` → `save_temp_image`. Gặp OMML thì cảnh báo.
- `parsers/json_parser.py`: mảng hoặc `{questions:[...]}`; nhận khóa tiếng Anh hoặc tiếng Việt, options dạng chuỗi, đáp án TF dạng `"ĐSĐS"`.
- `import_service.parse_file`: `[Mã nhánh]`/`node_path` → `node_id`; nếu có `[ID]` thì đoán nhánh từ tiền tố Smart ID.
- `import_service.commit`: mỗi câu gọi `taxonomy_service.resolve_import_target(node_id, form_name, category)` — tìm hoặc tạo nút Dạng theo tên (mã `D##` kế tiếp) và nút con LT/BT — rồi `create_question`; lỗi của câu nào trả về theo `key` của câu đó.
- `seed/samples.py`: `ensure_samples()` tạo `data/samples/sample_import.docx` và `.json` (ghi lại khi `SAMPLE_VERSION` đổi). Gọi trong `lifespan`.

### Frontend
- `components/editor/`: `FieldContext` (ô đang focus + upload ảnh), `SmartField` (textarea/input nhận snippet, dán/kéo thả ảnh; dùng `flushSync` để đặt con trỏ ngay sau khi chèn), `ChemToolbar` (nút dùng `onMouseDown preventDefault` để không mất focus), `TreePathSelect` (chọn nhánh nối tiếp), `QuestionPreview` (+ `collectLatexErrors`).
- `lib/latex.ts`: `findLatexErrors` (kiểm tra bằng KaTeX), `applySnippet` (tự bọc `$…$` nếu con trỏ ở ngoài công thức).
- `components/questions/QuestionEditor.tsx`: modal `size="full"`, chia đôi soạn/xem trước.
- `pages/ImportPage.tsx`: kéo thả file, file mẫu, thanh gán hàng loạt, `ImportRowCard` (cảnh báo chặn/mềm, sửa nhanh, xem trước), kết quả import.

## 11. Giai đoạn 3: tạo đề, trộn đề, xuất Word

### Ba cách tạo đề (đều đổ vào Giỏ đề `CartContext`)
1. **Tick chọn**: nút "Chọn vào đề" trên `QuestionCard` (`cart.toggle`), nút "Chọn cả N câu" ở đầu danh sách (`cart.addMany(items)`).
2. **Nhập theo ID**: `IdImportModal` → `POST /questions/resolve-ids` → xem trước câu hợp lệ / mã không tồn tại → nạp.
3. **Ma trận**: `MatrixModal` (dòng = nhánh bất kỳ cấp × LT/BT × mức độ × dạng thức × số câu; lưu ở `localStorage['chembank.matrix.v1']`; cột "Có sẵn" gọi `/matrix/availability` debounce 300ms). Chế độ "Thay giỏ" / "Thêm vào giỏ" (khi thêm: `exclude_ids` = câu đang trong giỏ).
- `services/exam_builder_service.py`: `_candidates` (subtree của nhánh + bộ lọc, kèm số lần dùng), `_pick` (xáo ngẫu nhiên rồi sort ổn định theo usage nếu `prefer_least_used`), `generate` (các dòng xử lý tuần tự, không bốc trùng), `swap`.
- **Đổi câu tương đương** (`swap`): nút trên từng dòng của giỏ. Tìm trong nút Dạng (cha của nút LT/BT), cùng `level` + `qtype` (giữ cấu trúc các phần), ưu tiên cùng LT/BT rồi mới nới; loại câu đang trong giỏ; nếu ưu tiên ít dùng thì chọn ngẫu nhiên trong nhóm có usage nhỏ nhất. Tùy chọn "Ưu tiên câu ít dùng nhất" dùng chung (`cart.preferLeastUsed`, `localStorage['chembank.preferLeastUsed']`).

### Trộn đề (`services/shuffle_service.py`)
- `build_layout(questions, …)`: nhóm MCQ→I, TF→II, SHORT→III, ESSAY→IV; đảo câu trong phần; đảo phương án MCQ trừ khi `mcq_locked` (phương án kiểu "Cả A và B", "Tất cả đều đúng"…, so khớp không dấu); tùy chọn đảo ý TF. Không truyền tùy chọn = **đề gốc**.
- `build_variants`: mỗi mã dùng `random.Random(f"{seed}:{code}")` ⇒ cùng seed + mã cho kết quả giống nhau (test dùng seed).

### Xuất Word (`exporters/`)
- `mhchem.py`: `ce_to_latex` dịch tập con mhchem (công thức, hệ số, điện tích `^2+`/`-` cuối, trạng thái, `.`/`*` ngậm nước, mũi tên `-> <- <-> <=> =` có điều kiện `[trên][dưới]`, `^` khí, `v` kết tủa). Mỗi chất được bọc `\mathrm{}` để ký hiệu nguyên tố in đứng. Quy tắc mhchem: số sau nguyên tố luôn là chỉ số (`NH4+` = NH₄⁺; điện tích nhiều đơn vị viết `Fe^3+`). `replace_ce` thay mọi `\ce{}` (cân ngoặc) trong một đoạn LaTeX.
- `omml.py`: `segments(text)` tách chữ / công thức (`$..$`, `$$..$$`, `\(..\)`, `\[..\]`, `\ce{}` đứng riêng) / ảnh `![](f)`, cùng quy tắc với `MathText`. `latex_to_omml(tex)` = `normalize_tex` (replace_ce + sửa vài lệnh KaTeX) → latex2mathml → mathml2omml → `<m:oMath>` (cache chuỗi bằng `lru_cache`). Lỗi → `ValueError`; exporter ghi chữ thô và gom vào `CANH_BAO.txt`. `plain_length` ước lượng độ dài hiển thị.
- `docx_exporter.py` (`DocBuilder`): A4, lề 2/1,5 cm, Times New Roman 12 (cả eastAsia), `rich()` chèn run/OMML/ảnh (ảnh ≤ 12×8 cm, định dạng lạ chuyển PNG qua Pillow). `rich_lines()` tách mỗi dòng thành một đoạn (tránh Word giãn chữ khi căn đều có ngắt dòng); dòng chỉ chứa ảnh được căn giữa. Header bảng 2 cột (Sở/Trường + "(Đề thi có NUMPAGES trang)" | Kỳ thi/Năm học/Môn/Thời gian), ô "Mã đề thi" có viền, dòng nguyên tử khối, tiêu đề Phần I–IV đúng mẫu Bộ, chân trang "Trang PAGE/NUMPAGES – Mã đề". Phương án MCQ: ≤ 19 ký tự → 4 cột, ≤ 40 → 2 cột, dài hơn → 1 cột, có ảnh → 2 cột (dùng tab stop).
- `build_answer_docx`: I. bảng đáp án (hàng = câu, cột = mã đề, chia nhóm 8 mã/bảng; TF ghi `a)Đ b)S…`), II. bảng đối chiếu vị trí câu gốc trong từng mã, III. hướng dẫn giải chi tiết theo đề gốc.
- Kiểm tra trực quan: mở .docx bằng Word qua COM (`Word.Application`, `SaveAs2(..., 17)` ra PDF), đếm `Document.OMaths`.

### Frontend
- `components/exams/ExamExportPanel.tsx` (tab "Trộn đề & Xuất Word" trong `ExamsPage`): header đề (nhớ lần trước ở `localStorage['chembank.examHeader.v1']` cho đề còn header mẫu "..."), nguyên tử khối (bật/tắt, sửa, khôi phục mẫu `DEFAULT_ATOMIC_MASSES`), mã đề + 3 tùy chọn trộn, nút tải (tự lưu thiết lập trước khi tải nếu có thay đổi), bảng đáp án các mã.
- `api/exams.ts`: `downloadFile(url)` tải qua `fetch` → blob, đọc tên file từ `Content-Disposition` (`filename*=UTF-8''…`), báo lỗi `detail` nếu có.

## 12. Giai đoạn 4: trợ lý AI sinh câu tương tự

### Backend
- `models/setting.py` + `services/settings_service.py`: bảng khóa/giá trị. `get_ai_settings` (che key), `update_ai_settings` (model không rỗng/không khoảng trắng; key `""` = xóa), `credentials(db, provider)` → `(key, model)` hoặc 400.
- `services/ai_service.py`:
  - `SYSTEM_PROMPT`: chuyên gia Hóa THPT, danh pháp IUPAC theo GDPT 2018, phản ứng chính xác, số liệu đẹp, định dạng mhchem `$\ce{}$`, quy tắc từng dạng thức. `OUTPUT_SCHEMA` = `{questions: [{qtype, level, content, options[{label, content, is_true}], answer, solution}]}` (mọi trường bắt buộc, `additionalProperties: false` cho structured output).
  - `build_user_prompt`: đường dẫn cây + câu gốc (ảnh `![](..)` → "[hình vẽ]") + chế độ + `qtype`/`level` đích (`target_of`: harder = +1 bậc, convert = `target_qtype`).
  - `call_claude`: SDK `anthropic` 2.x, `messages.stream(...).get_final_message()`, `max_tokens=32000`, `output_config.format = json_schema`. Model ≥ 4.6 gửi thêm `thinking: adaptive` + `effort: high` (`_claude_supports_adaptive`). Model trong `CLAUDE_FALLBACK_MODELS` (Opus 5.5/5, Sonnet 5.5, Fable 5.x) đi `client.beta.messages.stream` với beta `server-side-fallback-2026-07-01`, `fallbacks="default"`. Xử lý `stop_reason` refusal / max_tokens. Lỗi SDK → `_claude_error` (thông báo tiếng Việt). Lưu ý: SDK 2.x gửi API key bằng header `Authorization: Bearer`.
  - `call_gemini`: SDK `google-genai`, `generate_content` với `response_mime_type="application/json"` + `response_json_schema`. **Giữ biến `client`** trong suốt lời gọi (genai.Client tự đóng khi bị thu gom).
  - `parse_json` → `normalize_draft`: chuẩn hóa nhãn (MCQ A–D hoa, TF a–d thường), bỏ `is_true` ngoài TF, TF/ESSAY `answer=""`, chạy `question_service.validate_payload`, cảnh báo lệch dạng thức/mức độ, phương án trùng, `$` lẻ. Cảnh báo không chặn: giáo viên sửa rồi lưu.
- `config.py`: `DEFAULT_AI_SETTINGS`, `CLAUDE_MODEL_SUGGESTIONS`, `GEMINI_MODEL_SUGGESTIONS`, `AI_TIMEOUT_SECONDS`. **Kiểm thử**: `CHEMBANK_ANTHROPIC_BASE_URL` / `CHEMBANK_GEMINI_BASE_URL` trỏ tới máy chủ giả lập (Anthropic: SSE `/v1/messages`, `/v1/models/{id}`; Gemini: `/v1beta/models/{m}:generateContent`). Không dùng key thật khi test.

### Frontend
- `pages/AiSettingsPage.tsx` (nav "Cài đặt AI", `PageKey 'ai-settings'`): chọn nhà cung cấp mặc định, ô key `type=password` (nút hiện/ẩn, placeholder "Đã lưu ••••abcd"), model có `datalist` gợi ý, "Kiểm tra kết nối" (tự lưu trước nếu có thay đổi), xóa key, khối cảnh báo bảo mật.
- `components/ai/AiSimilarModal.tsx` (mở từ nút "AI" trên `QuestionCard` → `WorkspacePage.aiSource`): bước cấu hình (số câu 1–5, 4 chế độ, dạng thức đích, yêu cầu thêm, nhà cung cấp) → `DraftCard` (tick giữ lại, Sửa tại chỗ bằng `SmartField` + `ChemToolbar`, `QuestionPreview`). Sửa nội dung thì xóa cảnh báo của AI, chỉ giữ kiểm tra trực tiếp. "Lưu vào Ngân hàng" gọi `POST /questions` từng câu với `node_id` của câu gốc, `smart_id: null` (cấp tự động), `tags: 'AI'`, `source: 'AI (<model>) từ <SMARTID>'`.
## 13. Giai đoạn 5: Quản trị, tối ưu hiệu năng, sao lưu

### Backend
- `services/stats_service.py`: `get_stats` (1 truy vấn GROUP BY rồi cộng dồn lên cây; năm học tính từ 1/9: `school_year_of`, `school_year_range`).
- `services/jobs.py`: `start(kind, title, fn)` chạy `fn(job)` trong thread daemon, mỗi `kind` chỉ 1 tác vụ cùng lúc (409), giữ 20 tác vụ gần nhất trong bộ nhớ (mất khi khởi động lại). `job.progress(done, total, message)`.
- `services/maintenance_service.py`:
  - `image_usage(db)` = `{tên file: {question_id}}` từ tham chiếu `![](..)` trong content/solution/answer/options + cột `images`.
  - `scan_orphans` bỏ qua `tmp_*` mới hơn `TMP_ORPHAN_MIN_AGE_HOURS` (đang soạn). `move_to_trash` kiểm tra lại tham chiếu trước khi chuyển; `restore_trash`, `empty_trash`.
  - `compress_image(data, ext, max_width)`: đường tắt bỏ qua PNG bảng màu/JPEG đã gọn không cần thu nhỏ (chỉ đọc header); rộng > `max_width` (mặc định `OPTIMIZE_MAX_WIDTH`=1200) → LANCZOS; ≤ 256 màu → PNG bảng màu chính xác (không mất điểm ảnh); ≤ 8192 màu → PNG 256 màu không dither; ảnh chụp → JPEG q85. Chỉ ghi khi tiết kiệm ≥ 10% hoặc có thu nhỏ. Bỏ qua svg/gif/emf/wmf.
  - `optimize_images_job`: chỉ ảnh đang được dùng; cùng đuôi → ghi `.opt` rồi `os.replace`; đổi đuôi (PNG→JPG) → ghi file mới, `_rename_refs` cập nhật câu hỏi (ORM ⇒ search_text tự cập nhật), rồi mới xóa file cũ.
  - `optimize_database`: ensure_indexes → tính lại search_text → `engine.dispose()` → trên 1 kết nối AUTOCOMMIT: FTS rebuild + optimize, `PRAGMA quick_check`, REINDEX, ANALYZE, VACUUM, `PRAGMA optimize` → `engine.dispose()`.
- `services/export_service.py` + `exporters/xlsx_exporter.py`: nhóm theo 2 nút đầu (không tính nút LT/BT) của đường dẫn ⇒ mỗi Chương 1 sheet (tên ≤ 31 ký tự, không trùng), sheet "Tổng quan" có liên kết + SUM. Công thức giữ dạng LaTeX. `tree_order` = thứ tự duyệt cây.
- `exporters/book_exporter.py`: trang bìa → `A. CÂU HỎI LÝ THUYẾT` (nhóm "Chủ đề k." theo nút Dạng = cha của nút LT/BT, `form_node_of`) → `B. CÁC DẠNG BÀI TẬP` ("Dạng k.") → trong mỗi nhóm chia theo dạng thức → ngắt trang → bảng đáp án (5 cặp Câu/Đáp án mỗi hàng), đáp án Đ/S, hướng dẫn giải chi tiết. Dùng lại `DocBuilder` (OMML, ảnh, chân trang).
- `services/archive_service.py`: gói `LuuTru_<nhãn>_<thời gian>.zip` = `manifest.json` + `archive.json` (`format: chembank-archive`, mỗi câu kèm `path[{code,name,kind}]`, smart_id, seq, created_at, usage) + `images/`. Gói được `testzip` + đếm lại **trước** khi xóa câu khỏi CSDL; `keep_used` giữ câu có trong đề đã lưu; ảnh không còn ai dùng thì xóa. Nạp lại: dựng lại đường dẫn cây theo `code` (tạo nút thiếu), bỏ qua Smart ID đã có, ảnh trùng tên khác nội dung → đổi tên `-2`… và sửa tham chiếu.
- `services/backup_service.py`: `build_backup` chụp CSDL bằng SQLite backup API (nhất quán khi đang chạy) + toàn bộ ảnh (ảnh nén sẵn dùng ZIP_STORED). `restore_backup`: kiểm tra gói (quick_check + bảng bắt buộc) → `_auto_backup` (`data/backups/Truoc_khoi_phuc_*.zip`, giữ `AUTO_BACKUP_KEEP`=3) → `engine.dispose()` → backup API ghi đè `DB_PATH` (giữ `journal_mode=DELETE`) → thay thư mục ảnh → `prepare_database` (nâng cấp schema của gói cũ).

### Frontend
- Nav "Quản trị" (`PageKey 'admin'`) → `pages/AdminPage.tsx`, 4 tab: Thống kê, Tối ưu 1-click, Lưu trữ phân tách, Xuất & Sao lưu. Nút "Làm mới" nạp lại `stats` + cây.
- `components/admin/Charts.tsx`: thanh/cột CSS thuần, 1 sắc xanh cho độ lớn (`SERIES_1` = #257de0 / dark #338ced); LT/BT dùng cặp xanh/cam (`SERIES_2` = #f47230 / dark #e76624) đã kiểm tra mù màu trên nền #fff và #1E293B; giá trị ghi trực tiếp, tooltip khi rê chuột.
- Tác vụ nền: `waitJob(job, onProgress)` hỏi mỗi 600 ms. File lớn (sao lưu, gói lưu trữ) tải bằng thẻ `<a>` (`downloadDirect`), file nhỏ (xlsx/docx) bằng `downloadFile` để hiện lỗi `detail`. Khôi phục xong: xóa giỏ đề (`chembank.cart.v1`) rồi `location.reload()`.

### Kiểm thử đã làm
Bộ 10.000 câu + 250 ảnh lớn + 30 ảnh rác + 40 đề (script sinh dữ liệu chạy với `CHEMBANK_DATA_DIR` trỏ thư mục tạm): nén ảnh 689 MB → 89 MB, không mất tham chiếu; dọn rác/khôi phục thùng rác; tối ưu CSDL không sinh `.wal`; xuất Excel toàn bộ (1,4 MB) và sách chuyên đề (mở bằng Word: 101 trang, 496 Equation); lưu trữ năm học 2023-2024 (gỡ 2.691 câu, giữ 481 câu đã dùng) rồi nạp lại đủ; sao lưu 97 MB trong ~2 s và khôi phục vòng tròn.
## 14. Chuẩn bị đóng gói Desktop (thư mục dữ liệu + launcher)

### Thư mục dữ liệu (`backend/app_paths.py`, không import module backend nào khác)
- `config_dir()`: `CHEMBANK_CONFIG_DIR` (kiểm thử) > Windows `%APPDATA%\ChemBankStudio` > macOS `~/Library/Application Support/ChemBankStudio` > XDG. Chứa `app_config.json` (`{data_dir, data_dir_set_at}`, ghi nguyên tử bằng file tạm + `os.replace`), `instance.json` (cổng của bản đang chạy), `logs/chembank.log` (khi không có console).
- `is_desktop()` = đóng gói (`sys.frozen`) hoặc `CHEMBANK_DESKTOP=1` (launcher đặt). `resource_dir()` = `sys._MEIPASS` hoặc gốc mã nguồn ⇒ `FRONTEND_DIST`.
- `resolve_data_dir()` → `(path, nguồn, cảnh báo)`: `CHEMBANK_DATA_DIR` > `app_config.json` > mặc định (Desktop: `Documents/ChemBankStudio_Data` qua `SHGetFolderPathW`; mã nguồn: `ROOT/data` ⇒ script khởi động cũ **không đổi hành vi**). Thư mục đã cấu hình nhưng không tồn tại ⇒ dùng mặc định + `DATA_DIR_WARNING` (băng vàng ở giao diện), không tự tạo.
- `needs_setup()` = Desktop + không có biến môi trường + config chưa có `data_dir` ⇒ `FirstRunModal`.
- Đường dẫn được tính **một lần khi import `config.py`** ⇒ đổi thư mục dữ liệu = lưu config rồi khởi động lại tiến trình.

### `services/system_service.py`
- `inspect_folder`: chặn thư mục trong thư mục cài đặt (bản đóng gói), là file, thư mục cha không tồn tại, lồng trong/chứa thư mục hiện tại; đọc số câu bằng kết nối SQLite chỉ đọc.
- `set_data_dir(mode)`: `use` (dùng như có, kể cả dữ liệu sẵn), `copy` (backup API cho CSDL + copytree `images samples exports archives backups trash`), `fresh`; copy/fresh vào thư mục đã có `chembank.db` ⇒ 409 (không bao giờ ghi đè). Kiểm tra quyền ghi rồi mới lưu config.
- `pick_folder`: PowerShell `FolderBrowserDialog` (`-STA -EncodedCommand`, form TopMost làm owner, xuất UTF-8) / `osascript choose folder` / `zenity`. Chạy trên máy chủ ⇒ chỉ dùng được vì máy chủ là localhost.
- `request_restart`: 409 nếu `runtime.restart_hook` None (chạy bằng script); ngược lại hẹn 0,5 s: `engine.dispose()` rồi hook.

### Launcher (`backend/desktop.py`; điểm vào đóng gói `chembank_desktop.py`)
- `python -m backend.desktop [--port 8000] [--no-browser]`: nếu `instance.json` trỏ tới bản đang chạy (health OK) thì chỉ mở lại giao diện. Chọn cổng 8000 hoặc cổng trống bất kỳ; spawn tiến trình con `--serve --port N` (bản đóng gói: `[sys.executable, "--serve", …]`) với `CHEMBANK_DESKTOP=1`, `CHEMBANK_PORT`; chờ `/api/health` (`ready` + `app=="chembank-studio"`, tối đa 120 s) rồi mới mở giao diện (`open_ui`, hiện là `webbrowser`; bước sau thay bằng cửa sổ riêng).
- Tiến trình con: `uvicorn.Server` giữ `backend.main:app`; `runtime.restart_hook` ⇒ thoát mã `RESTART_CODE`=3 ⇒ launcher chạy lại trên **cùng cổng**; `shutdown_hook` ⇒ mã 0 ⇒ launcher thoát và xóa `instance.json`.
- Frontend: `restartAndWait()` (api/system.ts) gọi restart rồi hỏi health tới khi `pid` đổi, sau đó xóa giỏ đề + `location.reload()`.
- Launcher Python này dùng khi chạy thử từ mã nguồn; bản phát hành dùng vỏ Electron (mục 15) với cùng giao thức (health, mã 3, `--parent-pid`). `EXPORTS_DIR` đã tạo trong thư mục dữ liệu nhưng file xuất vẫn tải qua hộp thoại Lưu thành.

### Kiểm thử
Script dùng `CHEMBANK_CONFIG_DIR` + config trỏ thư mục tạm (không đụng `%APPDATA%`/Documents thật): chiếm cổng 8000 ⇒ launcher chọn cổng khác; health/`/`/system info; mở lần 2; inspect + chặn lồng + 409 ghi đè; copy ⇒ restart (~6 s, pid mới, cùng cổng) ⇒ dùng thư mục mới, giữ số câu, `journal_mode=delete`; shutdown ⇒ mã 0; thư mục mất ⇒ cảnh báo; `needs_setup`. Chụp giao diện bằng Chrome headless (vá `fetch` để giả lập `needs_setup`).
## 15. Bộ cài Desktop: PyInstaller + Electron (hướng dẫn người dùng: `BUILD_INSTALLER.md`)

- **Backend** `chembank_backend.py` → `main(["--serve", ...])` của `backend/desktop.py`. Tham số `--port`, `--parent-pid` (luồng `parent-watchdog` kiểm tra mỗi 2 s, cha mất ⇒ `os._exit(0)`; Windows dùng `OpenProcess` + `WaitForSingleObject`). Mã thoát: 3 = khởi động lại, 0 = tắt.
- **`chembank_backend.spec`**: onedir (khởi động ~2–3 s; onefile phải giải nén mỗi lần), `console=False`, `upx=False`; `datas` = `frontend/dist` + dữ liệu `docx` (templates), `latex2mathml` (unimathsymbols.txt), `openpyxl`, `certifi`; `hiddenimports` = `collect_submodules` của `backend`, `uvicorn`, `sqlalchemy.dialects.sqlite`, `latex2mathml`, `mathml2omml`, `openpyxl`, `docx` + plugin Pillow, `anthropic`, `google.genai`. Kết quả `build/backend/chembank_backend/` (~82 MB). Cảnh báo `python3t.dll` của `cryptography` là vô hại.
- **Electron** `desktop/` (Electron 45, electron-builder 26): `app/main.js` — khóa 1 bản (`requestSingleInstanceLock`), splash trong suốt không viền, `findPort(8000)`, spawn backend (`windowsHide`, env `CHEMBANK_DESKTOP=1`), chờ health có `pid` = tiến trình con, cửa sổ chính `maximize()` + `show()` rồi đóng splash; tiêu đề cố định; menu tiếng Việt (role chuẩn: copy/paste/zoom/reload/fullscreen/devtools + F5, Ctrl+Plus ẩn), menu chuột phải tự dựng; `will-download` ⇒ hộp thoại Lưu thành; liên kết ngoài mở bằng trình duyệt. Backend thoát mã 3 ⇒ chạy lại cùng cổng; mã 0 ⇒ thoát app; lỗi ⇒ hộp thoại (khởi động lại / mở log). `before-quit` ⇒ `POST /api/system/shutdown`, chờ ≤ 4 s, rồi `taskkill /T /F` (Windows) / SIGKILL. Đóng cửa sổ = thoát app (cả macOS).
- `app/preload.js` (contextIsolation + sandbox) expose `window.chembankDesktop {isDesktop, platform, pickFolder, openPath, appVersion}`; frontend đọc qua `lib/desktop.ts` (`DataFolderForm` dùng hộp thoại Electron, trang Cài đặt hệ thống có nút "Mở thư mục dữ liệu").
- Khi chạy `npm start` lúc phát triển: dùng `build/backend` nếu có, nếu không thì `CHEMBANK_PYTHON` (mặc định `python`) + `chembank_backend.py`.
- **electron-builder** (`desktop/package.json` › `build`): `extraResources` `../build/backend/chembank_backend` → `resources/backend`; Windows `nsis` (không oneClick, chọn thư mục, shortcut Desktop + Start Menu, tiếng Việt, không xóa AppData khi gỡ) → `ChemBank-Studio-Setup.exe` + `portable` → `ChemBank-Studio-Portable.exe`; macOS `dmg` → `ChemBank-Studio.dmg`, `identity: "-"` (ký ad-hoc), kiến trúc = máy build. Không ký số (`CSC_IDENTITY_AUTO_DISCOVERY=false`).
- **Icon**: `desktop/tools/make_icon.py` (Pillow, vẽ 4096 px rồi thu nhỏ) → `desktop/build/icon.{png,ico,icns}` + `desktop/app/assets/icon.png`.
- **Build 1-click**: `build_installer_windows.bat` → `build_installer.ps1` (UTF-8 BOM vì PowerShell 5.1; thông báo ASCII) và `build_installer_mac.command`. Tạo venv riêng `venv-build`, đánh dấu `node_modules/.chembank-platform` như script khởi động. Đầu ra trong `desktop/dist/` (gitignore cùng `/build/`).
- **Đã kiểm thử trên Windows 10**: backend .exe 19/19 (xuất Word/OMML, Excel, sách, sao lưu, nạp SDK AI với máy chủ giả, mã 3, watchdog, log ra file); app Electron bản cài (win-unpacked) và Portable 12/12 mỗi bản qua CDP (`--remote-debugging-port`, `CHEMBANK_CONFIG_DIR` trỏ thư mục tạm): splash, cửa sổ phóng to, cầu nối, restart cùng cổng, đóng cửa sổ ⇒ không còn `chembank_backend.exe`, cổng được giải phóng. Build đầy đủ lần đầu 9 phút 22 giây. Chưa chạy thử trình cài NSIS (tránh tạo shortcut/registry trên máy) và chưa build trên macOS.- **CI** `.github/workflows/build-desktop.yml`: trigger `push tags v*` + `workflow_dispatch`; job `build` (matrix `windows-latest` / `macos-latest`, `fail-fast: false`, Node 22, Python 3.12, `pip install -r backend/requirements.txt pyinstaller`) gọi `build_installer.ps1 -Python <python>` / `CHEMBANK_BUILD_PYTHON=… build_installer_mac.command` (có `-Python`/biến này thì script không tự tạo venv) → `upload-artifact`; job `release` (chỉ khi là tag, `contents: write`) gom artifact và `softprops/action-gh-release` đính kèm 3 file. Sửa script build ⇒ CI đổi theo (một nguồn duy nhất). Kho hiện chưa có remote: người dùng tự `git remote add` + push (không tự push).
## 16. Nhật ký tiến trình & mốc quay lại (cập nhật mỗi lần nâng cấp)

**Phiên làm việc mới: đọc mục này trước để biết đang ở đâu.** Khi xong một nâng cấp: thêm 1 dòng vào bảng mốc này **và** bảng có liên kết GitHub trong README (mục 9 › "Các mốc đã lưu": link `tree/<tag>` + `compare/<mốc trước>...<tag>`), cập nhật "Trạng thái hiện tại". Mọi tag mốc (kể cả `backup-before-*`) được đẩy lên GitHub khi người dùng cho phép đẩy.

### Các mốc (cũ → mới)
| Tag | Commit | Nội dung tại mốc | Ghi chú khi quay về |
|---|---|---|---|
| `v1.0-stable` = `checkpoint-before-desktop-packaging` | `416da41` | Bản web đủ 5 giai đoạn (GĐ1–GĐ5), chạy bằng `start_windows.bat` / `start_mac.command` | Dữ liệu luôn ở `data/` cạnh mã nguồn; không có trang Cài đặt hệ thống, không có Desktop |
| `backup-before-desktop-installer` | `35f5cd5` | + thư mục dữ liệu cấu hình được (`app_config.json`), trang Cài đặt hệ thống, launcher `backend/desktop.py`, `/api/system/*` (mục 14) | Chưa có PyInstaller/Electron |
| `backup-before-github-actions` | `ebc8642` | + bộ cài Desktop: `chembank_backend.spec`, vỏ Electron `desktop/`, icon, `build_installer_*`, `BUILD_INSTALLER.md` (mục 15) | Build bộ cài chỉ trên máy cá nhân |
| `v1.1.0` | `2e94fe4` | + GitHub Actions `build-desktop.yml` (build .exe + .dmg, đính kèm Release); CHANGELOG `[1.1.0]` | Tag này đã đẩy lên GitHub ⇒ là bản Release đầu tiên |
| `v1.1-stable` | (commit ghi mục này) | = `v1.1.0` + nhật ký tiến trình (mục 16); người dùng xác nhận ổn định 2026-12-04 | Mốc nên quay về nếu nâng cấp sau bị lỗi |

### Trạng thái hiện tại (2026-12-04)
- Kho GitHub (Private): `https://github.com/huynhkimbaotruc/Chembank-studio` (remote `origin`, nhánh `main`). Đẩy lên chỉ khi người dùng yêu cầu; máy này phải chạy `git push` trong tab Terminal của người dùng (Git Credential Manager mở trình duyệt đăng nhập), shell của Claude không xác thực được.
- Đã kiểm thử trên Windows 10: bản web + 10.000 câu (GĐ5), chế độ Desktop 20/20, backend .exe 19/19, app Electron (bản cài + Portable) 12/12, build trên bản clone sạch.
- **Chưa kiểm chứng**: lần chạy GitHub Actions đầu tiên của `v1.1.0` (đặc biệt job macOS — rủi ro ở bước ký ad-hoc `identity: "-"` cho file PyInstaller trong `.app`); trình cài NSIS `ChemBank-Studio-Setup.exe` chưa chạy cài thật; chưa build/chạy trên macOS thật; hộp thoại chọn thư mục chưa bấm thử bằng tay.
- Việc có thể làm tiếp: sửa CI theo log nếu job đỏ; dmg cho Mac Intel (`macos-15-intel`); ký số; tự cập nhật (electron-updater); các mục lộ trình ở mục 9.5.

### Quy trình cho lần nâng cấp tiếp theo
1. `git status` sạch → `git tag -a backup-before-<ten-tinh-nang> -m "..."` (mục 0).
2. Sửa → kiểm tra (typecheck/build frontend; chạy thử API; nếu đụng phần Desktop: build lại `build_installer.ps1 -SkipFrontend` hoặc chạy `desktop` bằng `npm start`).
3. CHANGELOG `[Chưa phát hành]` → commit tiếng Việt → thêm dòng vào bảng mốc ở trên.
4. Ra phiên bản: CHANGELOG `[X.Y.Z]`, `git tag -a vX.Y.Z`, đẩy `main` rồi đẩy tag ⇒ CI tạo Release. Tag `v*-stable` **không** kích hoạt CI (đã loại trừ trong workflow) nên đẩy lên làm mốc sao lưu được.

### Quay lại một mốc (rollback)
- **Mã nguồn**: `python restore_checkpoint.py` (chọn trong danh sách) hoặc `python restore_checkpoint.py --to v1.1-stable`. Script tạo tag `backup-before-restore-<thời gian>` rồi tạo **commit mới** đưa mã về mốc (không xóa lịch sử, không chạm `data/`). Sau đó build lại giao diện (script khởi động tự làm) và nếu dùng bản Desktop thì build lại bộ cài.
- **Dữ liệu** (`chembank.db`, ảnh) không theo Git: quay mã về mốc cũ không làm mất dữ liệu; migration chỉ THÊM cột nên mã cũ vẫn đọc được CSDL mới. Muốn quay dữ liệu: *Quản trị → Xuất & Sao lưu → Khôi phục* từ file `ChemBank_Backup_*.zip` hoặc `data/backups/Truoc_khoi_phuc_*.zip`.
- Quay về trước `backup-before-desktop-installer` (tức `v1.0-stable`): mã cũ không biết `app_config.json` ⇒ luôn dùng `data/` cạnh mã nguồn; nếu đang để dữ liệu ở thư mục khác (OneDrive…) thì sao lưu ở bản mới rồi khôi phục ở bản cũ.
- **Bản Desktop đã cài** không bị ảnh hưởng khi rollback mã nguồn; muốn dùng bản cũ thì cài lại bộ cài của Release tương ứng trên GitHub (dữ liệu vẫn giữ vì nằm ngoài thư mục cài đặt).
- **Trên GitHub**: không `push --force`, không xóa tag đã phát hành. Sau khi rollback cục bộ, đẩy `main` bình thường (commit khôi phục là commit mới).