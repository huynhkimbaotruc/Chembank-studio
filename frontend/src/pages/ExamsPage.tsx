import { ClipboardCopy, FileStack, FileText, Loader2, ShoppingBasket, Shuffle, Trash2 } from 'lucide-react';
import ExamExportPanel from '../components/exams/ExamExportPanel';
import { useCallback, useEffect, useState } from 'react';
import { examsApi } from '../api/exams';
import { CategoryBadge, LevelBadge, QTypeBadge } from '../components/common/Badges';
import CopyButton from '../components/common/CopyButton';
import MathText from '../components/common/MathText';
import QuestionBody from '../components/questions/QuestionBody';
import { useCart } from '../context/CartContext';
import { useToast } from '../context/ToastContext';
import { cn, copyText, formatDate } from '../lib/utils';
import type { ExamDetail, ExamSummary } from '../types';

interface Props {
  onOpenWorkspace: () => void;
}

export default function ExamsPage({ onOpenWorkspace }: Props) {
  const { notify } = useToast();
  const cart = useCart();
  const [exams, setExams] = useState<ExamSummary[]>([]);
  const [selected, setSelected] = useState<ExamDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [showAnswer, setShowAnswer] = useState(false);
  const [tab, setTab] = useState<'content' | 'export'>('content');

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const list = await examsApi.list();
      setExams(list);
      if (list.length && !selected) setSelected(await examsApi.get(list[0].id));
    } catch (e) {
      notify((e as Error).message, 'error');
    } finally {
      setLoading(false);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [notify]);

  useEffect(() => {
    load();
  }, [load]);

  const open = async (id: number) => {
    try {
      setSelected(await examsApi.get(id));
    } catch (e) {
      notify((e as Error).message, 'error');
    }
  };

  const remove = async (exam: ExamSummary) => {
    if (!window.confirm(`Xóa đề “${exam.title}”? Số lần đã dùng của các câu hỏi sẽ giảm tương ứng.`)) return;
    try {
      await examsApi.remove(exam.id);
      notify('Đã xóa đề thi.');
      setExams((cur) => cur.filter((x) => x.id !== exam.id));
      if (selected?.id === exam.id) setSelected(null);
    } catch (e) {
      notify((e as Error).message, 'error');
    }
  };

  const loadIntoCart = () => {
    if (!selected) return;
    const added = cart.addMany(selected.questions);
    if (!cart.title) cart.setTitle(`${selected.title} (bản sao)`);
    notify(`Đã nạp ${added} câu vào giỏ đề.`);
    onOpenWorkspace();
  };

  const copyExport = async () => {
    if (!selected) return;
    try {
      const text = await examsApi.exportText(selected.id, showAnswer);
      if (await copyText(text)) notify('Đã sao chép nội dung đề (dạng văn bản/LaTeX).');
    } catch (e) {
      notify((e as Error).message, 'error');
    }
  };

  return (
    <div className="flex h-full min-h-0">
      <aside className="panel w-[320px] shrink-0 border-r">
        <div className="flex items-center gap-2 px-4 pb-2 pt-4 text-sm font-semibold text-slate-800 dark:text-slate-100">
          <FileStack className="h-4 w-4 text-brand-600 dark:text-brand-300" /> Đề thi đã lưu
          <span className="ml-auto text-xs font-normal text-slate-400">{exams.length} đề</span>
        </div>
        <div className="scroll-thin min-h-0 flex-1 space-y-1.5 overflow-y-auto px-3 pb-4">
          {loading && exams.length === 0 ? (
            <div className="flex justify-center py-10">
              <Loader2 className="h-5 w-5 animate-spin text-slate-400" />
            </div>
          ) : exams.length === 0 ? (
            <p className="px-2 py-10 text-center text-sm text-slate-400">Chưa có đề thi nào. Hãy soạn đề trong Giỏ đề thi.</p>
          ) : (
            exams.map((ex) => (
              <button
                key={ex.id}
                onClick={() => open(ex.id)}
                className={cn(
                  'group w-full rounded-lg border px-3 py-2.5 text-left transition',
                  selected?.id === ex.id
                    ? 'border-brand-400 bg-brand-50/60 dark:border-brand-400/60 dark:bg-brand-500/10'
                    : 'border-transparent hover:bg-slate-100 dark:hover:bg-white/5',
                )}
              >
                <div className="flex items-start gap-2">
                  <FileText className="mt-0.5 h-4 w-4 shrink-0 text-slate-400" />
                  <div className="min-w-0 flex-1">
                    <div className="truncate text-sm font-medium text-slate-800 dark:text-slate-100">{ex.title}</div>
                    <div className="text-xs text-slate-500">
                      {ex.question_count} câu · {formatDate(ex.created_at)}
                    </div>
                    {ex.variant_codes.length > 0 && (
                      <div className="mt-1 truncate font-mono text-[11px] text-brand-700 dark:text-brand-300">
                        Mã đề: {ex.variant_codes.join(', ')}
                      </div>
                    )}
                  </div>
                  <span
                    role="button"
                    className="icon-btn h-6 w-6 opacity-0 hover:!text-rose-600 group-hover:opacity-100"
                    onClick={(e) => {
                      e.stopPropagation();
                      remove(ex);
                    }}
                    title="Xóa đề"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </span>
                </div>
              </button>
            ))
          )}
        </div>
      </aside>

      <section className="scroll-thin min-w-0 flex-1 overflow-y-auto">
        {!selected ? (
          <div className="flex h-full items-center justify-center text-sm text-slate-400">Chọn một đề để xem.</div>
        ) : (
          <div className="mx-auto max-w-4xl px-6 py-6">
            <div className="mb-5 flex flex-wrap items-start justify-between gap-3">
              <div>
                <h1 className="text-xl font-semibold tracking-tight text-slate-900 dark:text-white">{selected.title}</h1>
                <p className="text-sm text-slate-500">
                  {selected.question_count} câu · Tạo lúc {formatDate(selected.created_at)}
                </p>
                {selected.description && <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">{selected.description}</p>}
              </div>
              <div className="flex flex-wrap gap-2">
                <label className="btn-ghost cursor-pointer text-xs">
                  <input type="checkbox" checked={showAnswer} onChange={(e) => setShowAnswer(e.target.checked)} />
                  Hiện đáp án
                </label>
                <button
                  className="btn-outline text-xs"
                  onClick={async () => {
                    if (await copyText(selected.questions.map((q) => q.smart_id).join(', '))) notify('Đã sao chép danh sách ID.');
                  }}
                >
                  <ClipboardCopy className="h-3.5 w-3.5" /> Sao chép ID
                </button>
                <button className="btn-outline text-xs" onClick={copyExport}>
                  <FileText className="h-3.5 w-3.5" /> Sao chép nội dung đề
                </button>
                <button className="btn-primary text-xs" onClick={loadIntoCart}>
                  <ShoppingBasket className="h-3.5 w-3.5" /> Nạp vào giỏ đề
                </button>
              </div>
            </div>

            <div className="mb-4 flex gap-1 border-b border-slate-200/80 dark:border-ink-line/60">
              {(
                [
                  ['content', 'Nội dung đề gốc', FileText],
                  ['export', 'Trộn đề & Xuất Word', Shuffle],
                ] as const
              ).map(([key, label, Icon]) => (
                <button
                  key={key}
                  onClick={() => setTab(key)}
                  className={cn(
                    '-mb-px inline-flex items-center gap-1.5 border-b-2 px-3 py-2 text-sm font-medium transition',
                    tab === key
                      ? 'border-brand-600 text-slate-900 dark:border-brand-400 dark:text-white'
                      : 'border-transparent text-slate-500 hover:text-slate-800 dark:text-slate-400 dark:hover:text-slate-100',
                  )}
                >
                  <Icon className="h-4 w-4" /> {label}
                </button>
              ))}
            </div>

            {tab === 'export' ? (
              <ExamExportPanel
                exam={selected}
                onChanged={(ex) => {
                  setSelected(ex);
                  setExams((cur) => cur.map((x) => (x.id === ex.id ? { ...x, variant_codes: ex.variant_codes } : x)));
                }}
              />
            ) : (
            <ol className="space-y-3">
              {selected.questions.map((q, i) => (
                <li key={q.id} className="card p-4">
                  <div className="mb-2 flex flex-wrap items-center gap-1.5">
                    <span className="text-sm font-semibold text-slate-900 dark:text-white">Câu {i + 1}.</span>
                    <span className="smart-id">{q.smart_id}</span>
                    <CopyButton text={q.smart_id} />
                    <span className="ml-auto flex gap-1.5">
                      <LevelBadge level={q.level} />
                      <QTypeBadge qtype={q.qtype} />
                      <CategoryBadge category={q.category} />
                    </span>
                  </div>
                  <QuestionBody question={q} showAnswer={showAnswer} />
                  {showAnswer && q.qtype !== 'TF' && q.answer && (
                    <div className="mt-2 text-sm">
                      <span className="font-semibold text-emerald-600 dark:text-emerald-300">Đáp án: </span>
                      <MathText as="span" text={q.answer} />
                    </div>
                  )}
                </li>
              ))}
            </ol>
            )}
          </div>
        )}
      </section>
    </div>
  );
}
