// Hiển thị nội dung câu hỏi: đề + phương án / mệnh đề + hình ảnh. Dùng chung cho thẻ, chi tiết, đề thi.
import { imagesApi } from '../../api/images';
import { cn } from '../../lib/utils';
import type { Question } from '../../types';
import MathText from '../common/MathText';

interface Props {
  question: Pick<Question, 'qtype' | 'content' | 'options' | 'answer' | 'images'>;
  showAnswer?: boolean;
  compact?: boolean;
}

export default function QuestionBody({ question: q, showAnswer = false, compact = false }: Props) {
  return (
    <div className={cn('text-[14px] text-slate-800 dark:text-slate-100', compact && 'text-[13.5px]')}>
      <MathText text={q.content} />

      {q.images.length > 0 && (
        <div className="mt-2 flex flex-wrap gap-2">
          {q.images.map((img) => (
            <a key={img} href={imagesApi.url(img)} target="_blank" rel="noreferrer" onClick={(e) => e.stopPropagation()}>
              <img
                src={imagesApi.url(img)}
                alt=""
                className={cn(
                  'rounded-lg border border-slate-200 bg-white object-contain dark:border-ink-line',
                  compact ? 'max-h-28' : 'max-h-64',
                )}
              />
            </a>
          ))}
        </div>
      )}

      {q.qtype === 'MCQ' && q.options.length > 0 && (
        <div className={cn('mt-2 grid gap-x-4 gap-y-1', compact ? 'sm:grid-cols-2' : 'grid-cols-1 sm:grid-cols-2')}>
          {q.options.map((o) => {
            const correct = showAnswer && o.label.toUpperCase() === q.answer.trim().toUpperCase();
            return (
              <div
                key={o.label}
                className={cn(
                  'flex items-baseline gap-1.5 rounded-md px-1.5 py-0.5',
                  correct && 'bg-emerald-50 ring-1 ring-emerald-500/30 dark:bg-emerald-500/10',
                )}
              >
                <span className={cn('font-semibold', correct ? 'text-emerald-600 dark:text-emerald-300' : 'text-brand-700 dark:text-brand-300')}>
                  {o.label}.
                </span>
                <MathText as="span" text={o.content} />
              </div>
            );
          })}
        </div>
      )}

      {q.qtype === 'TF' && q.options.length > 0 && (
        <div className="mt-2 space-y-1">
          {q.options.map((o) => (
            <div key={o.label} className="flex items-baseline gap-1.5">
              <span className="font-semibold text-brand-700 dark:text-brand-300">{o.label})</span>
              <MathText as="span" text={o.content} className="flex-1" />
              {showAnswer && (
                <span
                  className={cn(
                    'badge shrink-0',
                    o.is_true
                      ? 'bg-emerald-50 text-emerald-700 ring-emerald-600/20 dark:bg-emerald-500/10 dark:text-emerald-300'
                      : 'bg-rose-50 text-rose-700 ring-rose-600/20 dark:bg-rose-500/10 dark:text-rose-300',
                  )}
                >
                  {o.is_true ? 'Đúng' : 'Sai'}
                </span>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
