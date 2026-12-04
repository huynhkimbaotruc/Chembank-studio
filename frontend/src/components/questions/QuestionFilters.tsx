import { ArrowDownUp, Search, X } from 'lucide-react';
import { useEffect, useState, type ReactNode } from 'react';
import { CATEGORIES, LEVELS, QTYPES } from '../../lib/constants';
import { cn } from '../../lib/utils';
import type { QuestionFilters as Filters, SortMode } from '../../types';

interface Props {
  value: Filters;
  onChange: (f: Filters) => void;
}

function toggleIn<T>(list: T[], v: T): T[] {
  return list.includes(v) ? list.filter((x) => x !== v) : [...list, v];
}

function Chip({ active, onClick, children }: { active: boolean; onClick: () => void; children: ReactNode }) {
  return (
    <button type="button" className={cn('chip', active && 'chip-active')} onClick={onClick}>
      {children}
    </button>
  );
}

export default function QuestionFilters({ value, onChange }: Props) {
  // Debounce ô tìm kiếm
  const [text, setText] = useState(value.q);
  useEffect(() => setText(value.q), [value.q]);
  useEffect(() => {
    if (text === value.q) return;
    const t = window.setTimeout(() => onChange({ ...value, q: text }), 280);
    return () => window.clearTimeout(t);
  }, [text, value, onChange]);

  const activeCount =
    value.levels.length + value.qtypes.length + value.categories.length + (value.usage ? 1 : 0);

  return (
    <div className="space-y-2.5">
      <div className="relative">
        <Search className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-slate-400" />
        <textarea
          rows={1}
          className="input min-h-[40px] resize-none py-2.5 pl-9 pr-9 leading-5"
          placeholder="Tìm theo từ khóa, LaTeX (\ce{H2SO4}), hoặc dán Smart ID (nhiều ID cách nhau bởi dấu phẩy)…"
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
              e.preventDefault();
              onChange({ ...value, q: text });
            }
          }}
        />
        {text && (
          <button className="icon-btn absolute right-1.5 top-1.5" onClick={() => setText('')} title="Xóa tìm kiếm">
            <X className="h-4 w-4" />
          </button>
        )}
      </div>

      <div className="flex flex-wrap items-center gap-1.5">
        <span className="mr-0.5 text-[11px] font-medium uppercase tracking-wide text-slate-400">Mức độ</span>
        {LEVELS.map((l) => (
          <Chip key={l.value} active={value.levels.includes(l.value)} onClick={() => onChange({ ...value, levels: toggleIn(value.levels, l.value) })}>
            {l.label}
          </Chip>
        ))}
        <span className="ml-2 mr-0.5 text-[11px] font-medium uppercase tracking-wide text-slate-400">Loại</span>
        {CATEGORIES.map((c) => (
          <Chip
            key={c.value}
            active={value.categories.includes(c.value)}
            onClick={() => onChange({ ...value, categories: toggleIn(value.categories, c.value) })}
          >
            {c.label}
          </Chip>
        ))}
      </div>

      <div className="flex flex-wrap items-center gap-1.5">
        <span className="mr-0.5 text-[11px] font-medium uppercase tracking-wide text-slate-400">Dạng thức</span>
        {QTYPES.map((t) => (
          <Chip key={t.value} active={value.qtypes.includes(t.value)} onClick={() => onChange({ ...value, qtypes: toggleIn(value.qtypes, t.value) })}>
            {t.label}
          </Chip>
        ))}
        <span className="ml-2 mr-0.5 text-[11px] font-medium uppercase tracking-wide text-slate-400">Trạng thái</span>
        <Chip active={value.usage === 'unused'} onClick={() => onChange({ ...value, usage: value.usage === 'unused' ? null : 'unused' })}>
          Chưa dùng
        </Chip>
        <Chip active={value.usage === 'used'} onClick={() => onChange({ ...value, usage: value.usage === 'used' ? null : 'used' })}>
          Đã dùng
        </Chip>

        <div className="ml-auto flex items-center gap-1.5">
          {activeCount > 0 && (
            <button
              className="text-xs font-medium text-slate-500 hover:text-rose-600 dark:text-slate-400"
              onClick={() => onChange({ ...value, levels: [], qtypes: [], categories: [], usage: null })}
            >
              Bỏ lọc ({activeCount})
            </button>
          )}
          <label className="flex items-center gap-1 text-xs text-slate-500">
            <ArrowDownUp className="h-3.5 w-3.5" />
            <select
              className="rounded-md border-0 bg-transparent py-0.5 pr-6 text-xs font-medium text-slate-600 focus:ring-0 dark:text-slate-300"
              value={value.sort}
              onChange={(e) => onChange({ ...value, sort: e.target.value as SortMode })}
            >
              <option value="smart_id">Theo Smart ID</option>
              <option value="newest">Mới nhất</option>
              <option value="usage">Dùng nhiều nhất</option>
            </select>
          </label>
        </div>
      </div>
    </div>
  );
}
