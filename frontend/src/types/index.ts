// Kiểu dữ liệu dùng chung — khớp 1-1 với backend/schemas

export type QType = 'MCQ' | 'TF' | 'SHORT' | 'ESSAY';
export type Level = 'NB' | 'TH' | 'VD' | 'VDC';
export type Category = 'LT' | 'BT';
export type UsageFilter = 'used' | 'unused';
export type SortMode = 'smart_id' | 'newest' | 'usage';

export interface TreeNode {
  id: number;
  parent_id: number | null;
  level: number;
  name: string;
  code: string;
  kind: Category | null;
  sort_order: number;
  question_count: number;
  path_code: string;
  children: TreeNode[];
}

export interface TreeResponse {
  total_questions: number;
  nodes: TreeNode[];
}

export interface NodeInput {
  parent_id?: number | null;
  name?: string;
  code?: string;
  kind?: Category | null;
  update_smart_ids?: boolean;
}

export interface NextSmartId {
  prefix: string;
  seq: number;
  smart_id: string;
  category: Category | null;
}

export interface OptionItem {
  label: string;
  content: string;
  is_true?: boolean | null;
}

export interface Question {
  id: number;
  smart_id: string;
  seq: number;
  node_id: number;
  node_path: string[];
  node_path_code: string;
  qtype: QType;
  level: Level;
  category: Category;
  content: string;
  options: OptionItem[];
  answer: string;
  solution: string;
  images: string[];
  tags: string;
  source: string;
  usage_count: number;
  created_at: string | null;
  updated_at: string | null;
}

export interface UsageItem {
  exam_id: number;
  title: string;
  created_at: string | null;
}

export interface QuestionDetail extends Question {
  usage_history: UsageItem[];
}

export interface QuestionInput {
  node_id: number;
  qtype: QType;
  level: Level;
  category?: Category | null;
  content: string;
  options: OptionItem[];
  answer: string;
  solution: string;
  images: string[];
  tags: string;
  source: string;
  smart_id?: string | null;
}

export interface QuestionPage {
  items: Question[];
  total: number;
  page: number;
  page_size: number;
}

export interface QuestionFilters {
  q: string;
  levels: Level[];
  qtypes: QType[];
  categories: Category[];
  usage: UsageFilter | null;
  sort: SortMode;
}

export interface ResolveIdsResult {
  found: Question[];
  missing: string[];
}

export interface ExamSummary {
  id: number;
  title: string;
  description: string;
  created_at: string | null;
  question_count: number;
  variant_codes: string[];
}

/** Thiết lập xuất đề (khớp backend/schemas/exam.py ExamSettings) */
export interface ExamSettings {
  so_gd: string;
  truong: string;
  ky_thi: string;
  mon: string;
  thoi_gian: string;
  nam_hoc: string;
  show_atomic_masses: boolean;
  atomic_masses: string;
  codes: string[];
  shuffle_questions: boolean;
  shuffle_mcq_options: boolean;
  shuffle_tf_statements: boolean;
}

export interface VariantItem {
  part: number; // 1..4 = Phần I..IV
  number: number;
  question_id: number;
  order: string[];
  answer: string;
}

export interface ExamVariant {
  code: string;
  created_at: string | null;
  items: VariantItem[];
}

export interface ExamDetail extends ExamSummary {
  questions: Question[];
  settings: ExamSettings;
  variants: ExamVariant[];
}

// ---------------- Ma trận đề (Giai đoạn 3)
export interface MatrixRow {
  node_id: number;
  category: Category | null;
  level: Level | null;
  qtype: QType | null;
  count: number;
}

export interface MatrixRowResult {
  index: number;
  requested: number;
  available: number;
  picked: number;
}

export interface MatrixResult {
  questions: Question[];
  rows: MatrixRowResult[];
}

// ---------------- Import hàng loạt (Giai đoạn 2)
export interface ParsedItem {
  index: number;
  qtype: QType;
  level: Level | null;
  category: Category | null;
  form_name: string | null;
  node_path: string | null;
  node_id: number | null;
  smart_id: string | null;
  content: string;
  options: OptionItem[];
  answer: string;
  solution: string;
  images: string[];
  tags: string;
  source: string;
  warnings: string[];
}

export interface ParseResult {
  source_name: string;
  format: 'docx' | 'json';
  items: ParsedItem[];
  warnings: string[];
}

export interface CommitItem {
  key: number;
  node_id: number;
  form_name: string | null;
  qtype: QType;
  level: Level;
  category: Category;
  content: string;
  options: OptionItem[];
  answer: string;
  solution: string;
  images: string[];
  tags: string;
  source: string;
  smart_id: string | null;
}

export interface CommitResult {
  created: { key: number; id: number; smart_id: string }[];
  errors: { key: number; message: string }[];
}

// ---------------------------------------------------------------- Giai đoạn 4: trợ lý AI
export type AiProvider = 'claude' | 'gemini';
export type AiMode = 'equivalent' | 'harder' | 'convert' | 'custom';

export interface AiSettings {
  provider: AiProvider;
  claude_model: string;
  gemini_model: string;
  anthropic_key_set: boolean;
  anthropic_key_hint: string;
  gemini_key_set: boolean;
  gemini_key_hint: string;
  claude_models: string[];
  gemini_models: string[];
}

/** Trường bỏ trống (undefined) = giữ nguyên; key = '' để xóa key đã lưu. */
export interface AiSettingsInput {
  provider?: AiProvider;
  claude_model?: string;
  gemini_model?: string;
  anthropic_key?: string;
  gemini_key?: string;
}

export interface GenerateSimilarInput {
  question_id: number;
  count: number;
  mode: AiMode;
  target_qtype?: QType | null;
  instructions?: string;
  provider?: AiProvider | null;
}

export interface AiDraft {
  qtype: QType;
  level: Level;
  content: string;
  options: OptionItem[];
  answer: string;
  solution: string;
  warnings: string[];
}

export interface GenerateSimilarResult {
  provider: AiProvider;
  model: string;
  source_id: number;
  node_id: number;
  category: Category;
  items: AiDraft[];
}

// ---------------------------------------------------------------- Giai đoạn 5: Quản trị
export interface CountItem {
  key: string;
  count: number;
}
export interface GradeStat {
  id: number;
  name: string;
  code: string;
  count: number;
  chapters: { id: number; name: string; code: string; count: number }[];
}
export interface AdminStats {
  generated_at: string;
  totals: { questions: number; exams: number; variants: number; nodes: number; ai_questions: number };
  grades: GradeStat[];
  by_level: CountItem[];
  by_qtype: CountItem[];
  by_category: CountItem[];
  level_category: { level: Level; LT: number; BT: number }[];
  usage: {
    unused: number;
    once: number;
    two_three: number;
    four_plus: number;
    top: { smart_id: string; count: number }[];
  };
  school_years: { year: string; count: number }[];
  monthly: { month: string; count: number }[];
  storage: {
    db_size: number;
    journal_present: boolean;
    images_size: number;
    images_count: number;
    tmp_count: number;
    tmp_size: number;
    trash_size: number;
    trash_count: number;
    archives_size: number;
    archives_count: number;
    backups_size: number;
    backups_count: number;
  };
  db: { indexes: number; missing_indexes: string[]; fts: boolean; free_ratio: number };
}

export interface Job<R = Record<string, unknown>> {
  id: string;
  kind: string;
  title: string;
  status: 'running' | 'done' | 'error';
  done: number;
  total: number;
  message: string;
  result: R;
  error: string | null;
  elapsed: number;
}

export interface ImageOptimizeResult {
  dry_run: boolean;
  scanned: number;
  changed: number;
  renamed: number;
  before: number;
  after: number;
  saved: number;
  errors: string[];
  samples: { name: string; before: number; after: number; note: string }[];
}

export interface DbOptimizeResult {
  integrity: string;
  indexes_created: string[];
  search_text_refreshed: number;
  fts: boolean;
  size_before: number;
  size_after: number;
  seconds: number;
}

export interface OrphanScan {
  orphans: { name: string; size: number; mtime: number; temp: boolean }[];
  total_size: number;
  missing: { name: string; smart_ids: string[] }[];
  referenced: number;
}

export interface ArchiveInfo {
  name: string;
  size: number;
  label: string;
  questions: number;
  images: number;
  created_at: string | null;
  valid: boolean;
}
export interface ArchivePreview {
  label: string;
  count: number;
  used: number;
}
export interface ArchiveCreateResult {
  name: string;
  label: string;
  archived: number;
  images: number;
  removed: number;
  kept_used: number;
  removed_images: number;
}
export interface ArchiveImportResult {
  created: number;
  skipped_existing: number;
  skipped_ids: string[];
  nodes_created: number;
  images_copied: number;
  label: string;
}
export interface RestoreResult {
  questions: number;
  exams: number;
  images: number;
  backup_info: Record<string, unknown>;
  safety_backup: string;
  upgraded: string[];
}
export interface AutoBackup {
  name: string;
  size: number;
  created_at: string;
}

// ---------------------------------------------------------------- Cài đặt hệ thống (chuẩn bị Desktop)
export interface SystemInfo {
  version: string;
  mode: 'desktop' | 'source';
  frozen: boolean;
  platform: string;
  data_dir: string;
  data_dir_source: 'env' | 'config' | 'default';
  data_dir_warning: string | null;
  default_data_dir: string;
  configured_data_dir: string | null;
  /** đã chọn thư mục khác nhưng chưa khởi động lại */
  restart_pending: boolean;
  config_path: string;
  needs_setup: boolean;
  env_override: boolean;
  can_restart: boolean;
  port: number | null;
  db_size: number;
}
export interface FolderInfo {
  path: string;
  exists: boolean;
  has_data: boolean;
  questions: number | null;
  db_size: number;
  is_current: boolean;
  problem: string | null;
}
export type DataDirMode = 'use' | 'copy' | 'fresh';
export interface DataDirResult {
  data_dir: string;
  mode: DataDirMode;
  copied: { files: number } | null;
  restart_required: boolean;
  can_restart: boolean;
  env_override: boolean;
}
export interface HealthInfo {
  status: string;
  ready: boolean;
  app: string;
  version: string;
  data_dir: string;
  mode: 'desktop' | 'source';
  frontend: boolean;
  pid: number;
  uptime: number;
}