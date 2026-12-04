import { ChevronRight, FileText, History, Loader2, MousePointerClick, Pencil, Plus, Check } from 'lucide-react';
import { useEffect, useState } from 'react';
import { questionsApi } from '../../api/questions';
import { useCart } from '../../context/CartContext';
import { formatDate } from '../../lib/utils';
import type { Question, QuestionDetail } from '../../types';
import { CategoryBadge, LevelBadge, QTypeBadge, UsageBadge } from '../common/Badges';
import CopyButton from '../common/CopyButton';
import MathText from '../common/MathText';
import QuestionBody from '../questions/QuestionBody';

interface Props {
  questionId: number | null;
  refreshKey: number;
  onEdit: (q: Question) => void;
}

export default function QuestionDetailPanel({ questionId, refreshKey, onEdit }: Props) {
  const [data, setData] = useState<QuestionDetail | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const cart = useCart();

  useEffect(() => {
    if (questionId == null) {
      setData(null);
      return;
    }
    let alive = true;
    setLoading(true);
    setError('');
    questionsApi
      .get(questionId)
      .then((d) => alive && setData(d))
      .catch((e) => alive && setError((e as Error).message))
      .finally(() => alive && setLoading(false));
    return () => {
      alive = false;
    };
  }, [questionId, refreshKey]);

  if (questionId == null) {
    return (
      <div className="flex h-full flex-col items-center justify-center gap-2 px-6 text-center text-sm text-slate-400">
        <MousePointerClick className="h-8 w-8 text-slate-300 dark:text-slate-600" />
        Chọn một câu hỏi ở cột giữa để xem chi tiết, lời giải và lịch sử sử dụng.
      </div>
    );
  }
  if (loading && !data) {
    return (
      <div className="flex h-full items-center justify-center">
        <Loader2 className="h-5 w-5 animate-spin text-slate-400" />
      </div>
    );
  }
  if (error) return <p className="p-4 text-sm text-rose-600">{error}</p>;
  if (!data) return null;

  const inCart = cart.has(data.id);

  return (
    <div className="space-y-5 p-4">
      <div>
        <div className="flex items-center gap-1">
          <span className="smart-id text-[13px]">{data.smart_id}</span>
          <CopyButton text={data.smart_id} title="Sao chép Smart ID" />
          <div className="ml-auto flex gap-1">
            <button className="btn-outline !px-2 !py-1 text-xs" onClick={() => onEdit(data)}>
              <Pencil className="h-3.5 w-3.5" /> Sửa
            </button>
            <button className={inCart ? 'btn-primary !px-2 !py-1 text-xs' : 'btn-outline !px-2 !py-1 text-xs'} onClick={() => cart.toggle(data)}>
              {inCart ? <Check className="h-3.5 w-3.5" /> : <Plus className="h-3.5 w-3.5" />}
              {inCart ? 'Trong giỏ' : 'Giỏ đề'}
            </button>
          </div>
        </div>
        <div className="mt-1.5 flex flex-wrap items-center gap-0.5 text-[11.5px] text-slate-500 dark:text-slate-400">
          {data.node_path.map((p, i) => (
            <span key={i} className="flex items-center gap-0.5">
              {i > 0 && <ChevronRight className="h-3 w-3 text-slate-300" />}
              {p}
            </span>
          ))}
        </div>
        <div className="mt-2 flex flex-wrap items-center gap-1.5">
          <LevelBadge level={data.level} />
          <QTypeBadge qtype={data.qtype} />
          <CategoryBadge category={data.category} />
          <span className="ml-auto">
            <UsageBadge count={data.usage_count} />
          </span>
        </div>
      </div>

      <section className="card p-4">
        <QuestionBody question={data} showAnswer />
        {(data.qtype === 'MCQ' || data.qtype === 'SHORT' || data.qtype === 'ESSAY') && data.answer && (
          <div className="mt-3 rounded-lg bg-emerald-50 px-3 py-2 text-sm dark:bg-emerald-500/10">
            <span className="font-semibold text-emerald-700 dark:text-emerald-300">Đáp án: </span>
            <MathText as="span" text={data.answer} />
          </div>
        )}
      </section>

      <section>
        <h3 className="mb-2 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-slate-500">
          <FileText className="h-3.5 w-3.5" /> Lời giải
        </h3>
        {data.solution.trim() ? (
          <MathText text={data.solution} className="text-[13.5px] text-slate-700 dark:text-slate-300" />
        ) : (
          <p className="text-sm italic text-slate-400">Chưa có lời giải.</p>
        )}
      </section>

      <section>
        <h3 className="mb-2 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-slate-500">
          <History className="h-3.5 w-3.5" /> Lịch sử sử dụng trong đề thi
        </h3>
        {data.usage_history.length === 0 ? (
          <p className="text-sm italic text-slate-400">Câu hỏi chưa được dùng trong đề nào.</p>
        ) : (
          <ul className="space-y-1.5">
            {data.usage_history.map((u) => (
              <li key={u.exam_id} className="flex items-center justify-between rounded-lg bg-slate-50 px-3 py-2 text-sm dark:bg-white/[0.03]">
                <span className="truncate font-medium text-slate-700 dark:text-slate-200">{u.title}</span>
                <span className="shrink-0 text-xs text-slate-400">{formatDate(u.created_at)}</span>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="grid grid-cols-2 gap-3 border-t border-slate-100 pt-3 text-xs text-slate-500 dark:border-ink-line/60">
        <div>
          <div className="font-medium uppercase tracking-wide text-slate-400">Từ khóa</div>
          <div className="mt-0.5 text-slate-600 dark:text-slate-300">{data.tags || '—'}</div>
        </div>
        <div>
          <div className="font-medium uppercase tracking-wide text-slate-400">Nguồn</div>
          <div className="mt-0.5 text-slate-600 dark:text-slate-300">{data.source || '—'}</div>
        </div>
        <div>
          <div className="font-medium uppercase tracking-wide text-slate-400">Tạo lúc</div>
          <div className="mt-0.5">{formatDate(data.created_at)}</div>
        </div>
        <div>
          <div className="font-medium uppercase tracking-wide text-slate-400">Cập nhật</div>
          <div className="mt-0.5">{formatDate(data.updated_at)}</div>
        </div>
      </section>
    </div>
  );
}
