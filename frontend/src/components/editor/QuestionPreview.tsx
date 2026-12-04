// Khung xem trước câu hỏi (dùng trong trình soạn thảo và trang Import).
import { AlertTriangle } from 'lucide-react';
import { useMemo } from 'react';
import { findLatexErrors } from '../../lib/latex';
import type { Category, Level, OptionItem, QType } from '../../types';
import { CategoryBadge, LevelBadge, QTypeBadge } from '../common/Badges';
import MathText from '../common/MathText';
import QuestionBody from '../questions/QuestionBody';

export interface PreviewData {
  qtype: QType;
  level: Level;
  category: Category;
  content: string;
  options: OptionItem[];
  answer: string;
  solution: string;
  images: string[];
}

/** Lỗi LaTeX của toàn bộ câu hỏi, kèm vị trí. */
export function collectLatexErrors(d: Pick<PreviewData, 'content' | 'options' | 'solution' | 'answer' | 'qtype'>): string[] {
  const out: string[] = [];
  findLatexErrors(d.content).forEach((e) => out.push(`Đề bài: ${e}`));
  if (d.qtype === 'MCQ' || d.qtype === 'TF')
    d.options.forEach((o) => findLatexErrors(o.content).forEach((e) => out.push(`Phương án ${o.label}: ${e}`)));
  findLatexErrors(d.answer).forEach((e) => out.push(`Đáp án: ${e}`));
  findLatexErrors(d.solution).forEach((e) => out.push(`Lời giải: ${e}`));
  return out;
}

export default function QuestionPreview({ data, smartId, showErrors = true }: { data: PreviewData; smartId?: string; showErrors?: boolean }) {
  const errors = useMemo(() => (showErrors ? collectLatexErrors(data) : []), [data, showErrors]);
  const solutionTitle = data.qtype === 'ESSAY' ? 'Hướng dẫn giải & thang điểm' : 'Lời giải chi tiết';

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-1.5">
        {smartId !== undefined && <span className="smart-id mr-1 text-[13px]">{smartId || 'SMART-ID'}</span>}
        <LevelBadge level={data.level} />
        <QTypeBadge qtype={data.qtype} />
        <CategoryBadge category={data.category} />
      </div>

      <div className="card p-4">
        {data.content.trim() ? (
          <QuestionBody question={data} showAnswer />
        ) : (
          <p className="text-sm italic text-slate-400">Nội dung câu hỏi sẽ hiển thị ở đây…</p>
        )}
        {(data.qtype === 'SHORT' || data.qtype === 'ESSAY') && data.answer.trim() && (
          <div className="mt-3 rounded-lg bg-emerald-50 px-3 py-2 text-sm dark:bg-emerald-500/10">
            <span className="font-semibold text-emerald-700 dark:text-emerald-300">{data.qtype === 'SHORT' ? 'Đáp số: ' : 'Đáp án: '}</span>
            <MathText as="span" text={data.answer} />
          </div>
        )}
      </div>

      {data.solution.trim() && (
        <div>
          <div className="mb-1.5 text-xs font-semibold uppercase tracking-wide text-slate-500">{solutionTitle}</div>
          <MathText text={data.solution} className="text-[13.5px] text-slate-700 dark:text-slate-300" />
        </div>
      )}

      {errors.length > 0 && (
        <div className="rounded-lg border border-amber-300/60 bg-amber-50 p-3 text-xs text-amber-800 dark:border-amber-400/30 dark:bg-amber-500/10 dark:text-amber-200">
          <div className="mb-1 flex items-center gap-1.5 font-semibold">
            <AlertTriangle className="h-3.5 w-3.5" /> Lỗi cú pháp LaTeX ({errors.length})
          </div>
          <ul className="list-disc space-y-0.5 pl-5">
            {errors.map((e, i) => (
              <li key={i}>{e}</li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
