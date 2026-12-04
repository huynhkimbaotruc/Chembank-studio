import { CheckSquare, Pencil, Sparkles, Square, Trash2 } from 'lucide-react';
import { memo } from 'react';
import { cn } from '../../lib/utils';
import type { Question } from '../../types';
import { CategoryBadge, LevelBadge, QTypeBadge, UsageBadge } from '../common/Badges';
import CopyButton from '../common/CopyButton';
import QuestionBody from './QuestionBody';

interface Props {
  question: Question;
  selected: boolean;
  inCart: boolean;
  onSelect: (q: Question) => void;
  onToggleCart: (q: Question) => void;
  onEdit: (q: Question) => void;
  onDelete: (q: Question) => void;
  onAi: (q: Question) => void;
}

function QuestionCardImpl({ question: q, selected, inCart, onSelect, onToggleCart, onEdit, onDelete, onAi }: Props) {
  return (
    <article
      onClick={() => onSelect(q)}
      className={cn(
        'card group cursor-pointer p-4 transition hover:shadow-lift',
        selected && 'ring-2 ring-brand-500/60 dark:ring-brand-400/60',
        inCart && !selected && 'border-l-[3px] border-l-brand-500',
      )}
    >
      <header className="mb-2.5 flex items-center gap-2">
        <div className="flex min-w-0 items-center gap-0.5 rounded-md bg-brand-50/70 py-0.5 pl-2 pr-0.5 dark:bg-brand-500/10">
          <span className="smart-id truncate">{q.smart_id}</span>
          <CopyButton text={q.smart_id} title="Sao chép Smart ID" />
        </div>
        <div className="ml-auto flex shrink-0 items-center gap-0.5 opacity-60 transition group-hover:opacity-100">
          <button
            className="btn mr-0.5 !px-2 !py-1 text-xs text-violet-700 hover:bg-violet-50 dark:text-violet-300 dark:hover:bg-violet-500/10"
            title="Sinh câu tương tự (AI)"
            onClick={(e) => {
              e.stopPropagation();
              onAi(q);
            }}
          >
            <Sparkles className="h-3.5 w-3.5" />
            AI
          </button>
          <button
            className="icon-btn"
            title="Sửa câu hỏi"
            onClick={(e) => {
              e.stopPropagation();
              onEdit(q);
            }}
          >
            <Pencil className="h-3.5 w-3.5" />
          </button>
          <button
            className="icon-btn hover:!text-rose-600"
            title="Xóa câu hỏi"
            onClick={(e) => {
              e.stopPropagation();
              onDelete(q);
            }}
          >
            <Trash2 className="h-3.5 w-3.5" />
          </button>
          <button
            onClick={(e) => {
              e.stopPropagation();
              onToggleCart(q);
            }}
            className={cn(
              'btn ml-1 !px-2 !py-1 text-xs',
              inCart
                ? 'bg-brand-600 text-white hover:bg-brand-700 dark:bg-brand-500'
                : 'border border-slate-200 text-slate-600 hover:border-brand-400 hover:text-brand-700 dark:border-ink-line dark:text-slate-300',
            )}
            title={inCart ? 'Bỏ khỏi giỏ đề' : 'Tick chọn câu này vào giỏ đề'}
            aria-pressed={inCart}
          >
            {inCart ? <CheckSquare className="h-3.5 w-3.5" /> : <Square className="h-3.5 w-3.5" />}
            {inCart ? 'Đã chọn' : 'Chọn vào đề'}
          </button>
        </div>
      </header>

      <div className="max-h-80 overflow-hidden">
        <QuestionBody question={q} compact />
      </div>

      <footer className="mt-3 flex flex-wrap items-center gap-1.5 border-t border-slate-100 pt-2.5 dark:border-ink-line/50">
        <LevelBadge level={q.level} />
        <QTypeBadge qtype={q.qtype} />
        <CategoryBadge category={q.category} />
        <span className="ml-auto truncate text-[11px] text-slate-400" title={q.node_path.join(' › ')}>
          {q.node_path.slice(-3, -1).join(' › ')}
        </span>
        <UsageBadge count={q.usage_count} />
      </footer>
    </article>
  );
}

const QuestionCard = memo(QuestionCardImpl);
export default QuestionCard;
