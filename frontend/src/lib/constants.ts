import type { Category, Level, QType } from '../types';

export const LEVELS: { value: Level; label: string; short: string; tone: string }[] = [
  { value: 'NB', label: 'Nhận biết', short: 'NB', tone: 'emerald' },
  { value: 'TH', label: 'Thông hiểu', short: 'TH', tone: 'sky' },
  { value: 'VD', label: 'Vận dụng', short: 'VD', tone: 'amber' },
  { value: 'VDC', label: 'Vận dụng cao', short: 'VDC', tone: 'rose' },
];

export const QTYPES: { value: QType; label: string; short: string }[] = [
  { value: 'MCQ', label: 'Nhiều lựa chọn', short: 'TN' },
  { value: 'TF', label: 'Đúng – Sai', short: 'Đ/S' },
  { value: 'SHORT', label: 'Trả lời ngắn', short: 'TLN' },
  { value: 'ESSAY', label: 'Tự luận', short: 'TL' },
];

export const CATEGORIES: { value: Category; label: string }[] = [
  { value: 'LT', label: 'Lý thuyết' },
  { value: 'BT', label: 'Bài tập' },
];

export const TREE_LEVEL_LABELS: Record<number, string> = {
  1: 'Khối lớp / Chuyên đề',
  2: 'Chương',
  3: 'Bài học',
  4: 'Dạng câu hỏi',
  5: 'Phân loại (LT/BT)',
};

export const MAX_DEPTH = 5;

// Giai đoạn 3 — mẫu bảng nguyên tử khối (giống backend/config.py DEFAULT_ATOMIC_MASSES)
export const DEFAULT_ATOMIC_MASSES =
  'H = 1; Li = 7; C = 12; N = 14; O = 16; Na = 23; Mg = 24; Al = 27; P = 31; S = 32; Cl = 35,5; ' +
  'K = 39; Ca = 40; Cr = 52; Mn = 55; Fe = 56; Cu = 64; Zn = 65; Br = 80; Ag = 108; Ba = 137.';

export const PART_LABELS: Record<number, string> = {
  1: 'Phần I · Nhiều lựa chọn',
  2: 'Phần II · Đúng – Sai',
  3: 'Phần III · Trả lời ngắn',
  4: 'Phần IV · Tự luận',
};
export const QTYPE_PART: Record<string, number> = { MCQ: 1, TF: 2, SHORT: 3, ESSAY: 4 };

export const levelLabel = (v: string) => LEVELS.find((l) => l.value === v)?.label ?? v;
export const qtypeLabel = (v: string) => QTYPES.find((l) => l.value === v)?.label ?? v;
export const categoryLabel = (v: string) => CATEGORIES.find((l) => l.value === v)?.label ?? v;

// Lớp màu Tailwind viết đầy đủ để JIT nhận diện
export const LEVEL_BADGE: Record<Level, string> = {
  NB: 'bg-emerald-50 text-emerald-700 ring-emerald-600/20 dark:bg-emerald-500/10 dark:text-emerald-300 dark:ring-emerald-400/20',
  TH: 'bg-sky-50 text-sky-700 ring-sky-600/20 dark:bg-sky-500/10 dark:text-sky-300 dark:ring-sky-400/20',
  VD: 'bg-amber-50 text-amber-700 ring-amber-600/20 dark:bg-amber-500/10 dark:text-amber-300 dark:ring-amber-400/20',
  VDC: 'bg-rose-50 text-rose-700 ring-rose-600/20 dark:bg-rose-500/10 dark:text-rose-300 dark:ring-rose-400/20',
};

export const LEVEL_BAR: Record<Level, string> = {
  NB: 'bg-emerald-500',
  TH: 'bg-sky-500',
  VD: 'bg-amber-500',
  VDC: 'bg-rose-500',
};
