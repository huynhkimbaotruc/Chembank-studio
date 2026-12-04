// Biểu đồ thanh tối giản (CSS thuần) cho trang Quản trị.
// Màu: 1 sắc (xanh) cho độ lớn; LT/BT dùng cặp xanh/cam đã kiểm tra mù màu (light #fff & dark #1E293B).
import { useState } from 'react';
import { cn } from '../../lib/utils';

export const SERIES_1 = 'bg-[#257de0] dark:bg-[#338ced]';
export const SERIES_2 = 'bg-[#f47230] dark:bg-[#e76624]';

const fmt = (n: number) => n.toLocaleString('vi-VN');
const pct = (n: number, total: number) => (total ? `${Math.round((n / total) * 1000) / 10}%` : '0%');

export interface BarDatum {
  key: string | number;
  label: string;
  value: number;
  hint?: string;
}

/** Thanh ngang: nhãn bên trái, giá trị ghi trực tiếp ở cuối thanh, rê chuột để xem tỉ lệ. */
export function HBarList({ data, total, labelWidth = 'w-40', empty = 'Chưa có dữ liệu' }: {
  data: BarDatum[];
  total?: number;
  labelWidth?: string;
  empty?: string;
}) {
  const [hover, setHover] = useState<string | number | null>(null);
  const max = Math.max(1, ...data.map((d) => d.value));
  const sum = total ?? data.reduce((s, d) => s + d.value, 0);
  if (!data.length) return <p className="py-4 text-center text-xs text-slate-400">{empty}</p>;
  return (
    <ul className="space-y-0.5" role="list">
      {data.map((d) => (
        <li
          key={d.key}
          className={cn(
            'relative flex items-center gap-3 rounded-md px-1.5 py-1 text-xs transition',
            hover === d.key && 'bg-slate-100 dark:bg-white/5',
          )}
          onMouseEnter={() => setHover(d.key)}
          onMouseLeave={() => setHover(null)}
        >
          <span className={cn('shrink-0 truncate text-slate-600 dark:text-slate-300', labelWidth)} title={d.label}>
            {d.label}
          </span>
          <span className="flex min-w-0 flex-1 items-center gap-2">
            <span
              className={cn('h-3 rounded-r-[4px]', SERIES_1, d.value === 0 && 'opacity-0')}
              style={{ width: `${(d.value / max) * 100}%`, minWidth: d.value ? 2 : 0 }}
            />
            <span className="shrink-0 tabular-nums text-slate-700 dark:text-slate-200">{fmt(d.value)}</span>
          </span>
          {hover === d.key && (
            <span className="pointer-events-none absolute right-1 top-1/2 z-10 -translate-y-1/2 rounded-md bg-slate-900 px-2 py-1 text-[11px] text-white shadow-lg dark:bg-slate-100 dark:text-slate-900">
              {d.hint ?? d.label}: {fmt(d.value)} câu · {pct(d.value, sum)}
            </span>
          )}
        </li>
      ))}
    </ul>
  );
}

/** Cột đứng theo thời gian (tháng / năm học). */
export function ColumnChart({ data, height = 120 }: { data: BarDatum[]; height?: number }) {
  const [hover, setHover] = useState<string | number | null>(null);
  const max = Math.max(1, ...data.map((d) => d.value));
  if (!data.length) return <p className="py-4 text-center text-xs text-slate-400">Chưa có dữ liệu</p>;
  return (
    <div>
      <div className="relative flex items-end gap-[2px] border-b border-slate-200 dark:border-ink-line" style={{ height }}>
        {data.map((d) => (
          <div
            key={d.key}
            className="group relative flex h-full flex-1 items-end"
            onMouseEnter={() => setHover(d.key)}
            onMouseLeave={() => setHover(null)}
          >
            <div
              className={cn('w-full rounded-t-[4px] transition', SERIES_1, hover != null && hover !== d.key && 'opacity-50')}
              style={{ height: `${(d.value / max) * 100}%`, minHeight: d.value ? 2 : 0 }}
            />
            {hover === d.key && (
              <span className="pointer-events-none absolute bottom-full left-1/2 z-10 mb-1 -translate-x-1/2 whitespace-nowrap rounded-md bg-slate-900 px-2 py-1 text-[11px] text-white shadow-lg dark:bg-slate-100 dark:text-slate-900">
                {d.hint ?? d.label}: {fmt(d.value)} câu
              </span>
            )}
          </div>
        ))}
      </div>
      <div className="mt-1 flex gap-[2px] text-[10px] text-slate-400">
        {data.map((d, i) => (
          <span key={d.key} className="flex-1 truncate text-center">
            {data.length <= 12 || i % 2 === 0 ? d.label : ''}
          </span>
        ))}
      </div>
    </div>
  );
}

/** Thanh tỉ lệ 2 phần (Lý thuyết / Bài tập), có nhãn trực tiếp + chú giải. */
export function SplitBar({ a, b, labels, height = 'h-4' }: {
  a: number;
  b: number;
  labels: [string, string];
  height?: string;
}) {
  const total = a + b;
  return (
    <div>
      <div className={cn('flex w-full gap-[2px] overflow-hidden rounded-[4px] bg-slate-100 dark:bg-white/5', height)}>
        {a > 0 && <div className={SERIES_1} style={{ width: `${(a / Math.max(1, total)) * 100}%` }} title={`${labels[0]}: ${fmt(a)} (${pct(a, total)})`} />}
        {b > 0 && <div className={SERIES_2} style={{ width: `${(b / Math.max(1, total)) * 100}%` }} title={`${labels[1]}: ${fmt(b)} (${pct(b, total)})`} />}
      </div>
      <div className="mt-1.5 flex justify-between text-xs text-slate-600 dark:text-slate-300">
        <span className="inline-flex items-center gap-1.5">
          <span className={cn('h-2.5 w-2.5 rounded-sm', SERIES_1)} />
          {labels[0]} <b className="tabular-nums">{fmt(a)}</b> <span className="text-slate-400">({pct(a, total)})</span>
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className={cn('h-2.5 w-2.5 rounded-sm', SERIES_2)} />
          {labels[1]} <b className="tabular-nums">{fmt(b)}</b> <span className="text-slate-400">({pct(b, total)})</span>
        </span>
      </div>
    </div>
  );
}

export function StatTile({ label, value, sub, tone }: { label: string; value: string; sub?: string; tone?: 'warn' }) {
  return (
    <div className="card px-4 py-3">
      <div className="text-[11px] font-medium uppercase tracking-wide text-slate-500 dark:text-slate-400">{label}</div>
      <div
        className={cn(
          'mt-0.5 text-2xl font-semibold tabular-nums tracking-tight',
          tone === 'warn' ? 'text-amber-600 dark:text-amber-300' : 'text-slate-900 dark:text-white',
        )}
      >
        {value}
      </div>
      {sub && <div className="mt-0.5 truncate text-xs text-slate-500 dark:text-slate-400">{sub}</div>}
    </div>
  );
}
