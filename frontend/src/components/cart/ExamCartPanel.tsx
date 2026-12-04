import {
  DndContext,
  KeyboardSensor,
  PointerSensor,
  closestCenter,
  useSensor,
  useSensors,
  type DragEndEvent,
} from '@dnd-kit/core';
import {
  SortableContext,
  arrayMove,
  sortableKeyboardCoordinates,
  useSortable,
  verticalListSortingStrategy,
} from '@dnd-kit/sortable';
import { CSS } from '@dnd-kit/utilities';
import {
  ClipboardList,
  Grid3x3,
  GripVertical,
  ListChecks,
  Loader2,
  RefreshCw,
  Save,
  ShoppingBasket,
  Trash2,
  X,
} from 'lucide-react';
import { useMemo, useState } from 'react';
import { examsApi } from '../../api/exams';
import { useCart } from '../../context/CartContext';
import { useToast } from '../../context/ToastContext';
import { LEVEL_BAR, LEVELS, QTYPES } from '../../lib/constants';
import { cn, copyText } from '../../lib/utils';
import type { Question, TreeNode } from '../../types';
import { LevelBadge, QTypeBadge } from '../common/Badges';
import MathText from '../common/MathText';
import IdImportModal from './IdImportModal';
import MatrixModal from './MatrixModal';

interface Props {
  onSelect: (q: Question) => void;
  onSaved: () => void;
  tree: TreeNode[];
  defaultNodeId: number | null;
}

export default function ExamCartPanel({ onSelect, onSaved, tree, defaultNodeId }: Props) {
  const cart = useCart();
  const { notify } = useToast();
  const [busy, setBusy] = useState<'save' | null>(null);
  const [swapping, setSwapping] = useState<number | null>(null);
  const [dialog, setDialog] = useState<'ids' | 'matrix' | null>(null);

  const sensors = useSensors(
    useSensor(PointerSensor, { activationConstraint: { distance: 4 } }),
    useSensor(KeyboardSensor, { coordinateGetter: sortableKeyboardCoordinates }),
  );

  const stats = useMemo(() => {
    const byLevel = Object.fromEntries(LEVELS.map((l) => [l.value, 0])) as Record<string, number>;
    const byType = Object.fromEntries(QTYPES.map((t) => [t.value, 0])) as Record<string, number>;
    let lt = 0;
    for (const q of cart.items) {
      byLevel[q.level] = (byLevel[q.level] ?? 0) + 1;
      byType[q.qtype] = (byType[q.qtype] ?? 0) + 1;
      if (q.category === 'LT') lt++;
    }
    return { byLevel, byType, lt, bt: cart.items.length - lt };
  }, [cart.items]);

  const total = cart.items.length;

  const onDragEnd = (e: DragEndEvent) => {
    const { active, over } = e;
    if (!over || active.id === over.id) return;
    const from = cart.items.findIndex((q) => q.id === active.id);
    const to = cart.items.findIndex((q) => q.id === over.id);
    if (from >= 0 && to >= 0) cart.setItems(arrayMove(cart.items, from, to));
  };

  // Đổi câu tương đương: cùng Dạng bài, mức độ, dạng thức; không trùng câu đang có trong giỏ
  const swap = async (q: Question) => {
    setSwapping(q.id);
    try {
      const fresh = await examsApi.swap(
        q.id,
        cart.items.map((x) => x.id),
        cart.preferLeastUsed,
      );
      cart.replace(q.id, fresh);
      notify(`Đã đổi ${q.smart_id} → ${fresh.smart_id}`);
    } catch (e) {
      notify((e as Error).message, 'error');
    } finally {
      setSwapping(null);
    }
  };

  const save = async () => {
    if (!total) return;
    const title = cart.title.trim() || `Đề thi ${new Date().toLocaleDateString('vi-VN')}`;
    setBusy('save');
    try {
      const exam = await examsApi.create(title, '', cart.items.map((q) => q.id));
      notify(
        `Đã lưu “${exam.title}” (${exam.question_count} câu).\nVào “Đề thi đã lưu” để trộn mã đề & xuất Word.`,
      );
      cart.clear();
      onSaved();
    } catch (e) {
      notify((e as Error).message, 'error');
    } finally {
      setBusy(null);
    }
  };

  return (
    <div className="space-y-4 p-4">
      {/* Tổng quan */}
      <div className="card p-4">
        <div className="flex items-end justify-between">
          <div>
            <div className="text-xs font-medium uppercase tracking-wide text-slate-500">Tổng số câu</div>
            <div className="text-3xl font-semibold tracking-tight text-slate-900 dark:text-white">{total}</div>
          </div>
          <div className="text-right text-xs text-slate-500">
            <div>
              Lý thuyết: <b className="text-slate-700 dark:text-slate-200">{stats.lt}</b>
            </div>
            <div>
              Bài tập: <b className="text-slate-700 dark:text-slate-200">{stats.bt}</b>
            </div>
          </div>
        </div>
        <div className="mt-3 flex h-2 overflow-hidden rounded-full bg-slate-100 dark:bg-white/5">
          {total > 0 &&
            LEVELS.map((l) =>
              stats.byLevel[l.value] ? (
                <div
                  key={l.value}
                  className={cn(LEVEL_BAR[l.value], 'transition-all')}
                  style={{ width: `${(stats.byLevel[l.value] / total) * 100}%` }}
                  title={`${l.label}: ${stats.byLevel[l.value]}`}
                />
              ) : null,
            )}
        </div>
        <div className="mt-2 grid grid-cols-4 gap-1 text-center text-[11px]">
          {LEVELS.map((l) => (
            <div key={l.value}>
              <div className="flex items-center justify-center gap-1 text-slate-500">
                <span className={cn('h-1.5 w-1.5 rounded-full', LEVEL_BAR[l.value])} />
                {l.short}
              </div>
              <div className="font-semibold text-slate-800 dark:text-slate-100">
                {stats.byLevel[l.value]}
                <span className="font-normal text-slate-400">
                  {total ? ` · ${Math.round((stats.byLevel[l.value] / total) * 100)}%` : ''}
                </span>
              </div>
            </div>
          ))}
        </div>
        <div className="mt-3 flex flex-wrap gap-1.5 border-t border-slate-100 pt-3 dark:border-ink-line/60">
          {QTYPES.map((t) => (
            <span key={t.value} className="badge-muted">
              {t.label}: <b>{stats.byType[t.value]}</b>
            </span>
          ))}
        </div>
      </div>

      {/* 3 phương thức tạo đề */}
      <div>
        <label className="label">Thêm câu vào đề</label>
        <div className="grid grid-cols-2 gap-2">
          <button className="btn-outline !justify-start text-xs" onClick={() => setDialog('ids')}>
            <ListChecks className="h-4 w-4 text-brand-600 dark:text-brand-300" /> Nhập nhanh theo ID
          </button>
          <button className="btn-outline !justify-start text-xs" onClick={() => setDialog('matrix')}>
            <Grid3x3 className="h-4 w-4 text-brand-600 dark:text-brand-300" /> Sinh theo ma trận
          </button>
        </div>
        <p className="mt-1.5 text-[11px] text-slate-400">
          Hoặc tick “Chọn vào đề” trên từng câu ở cột giữa (duyệt theo Chương / Bài / Dạng ở cây bên trái).
        </p>
      </div>
      <IdImportModal open={dialog === 'ids'} onClose={() => setDialog(null)} />
      <MatrixModal
        open={dialog === 'matrix'}
        onClose={() => setDialog(null)}
        tree={tree}
        defaultNodeId={defaultNodeId}
      />

      {/* Danh sách câu trong giỏ */}
      <div>
        <div className="mb-2 flex items-center justify-between">
          <span className="label !mb-0">Thứ tự câu hỏi (kéo thả để sắp xếp)</span>
          {total > 0 && (
            <div className="flex gap-0.5">
              <button
                className="icon-btn"
                title="Sao chép danh sách Smart ID"
                onClick={async () => {
                  if (await copyText(cart.items.map((q) => q.smart_id).join(', '))) notify('Đã sao chép danh sách ID.');
                }}
              >
                <ClipboardList className="h-4 w-4" />
              </button>
              <button
                className="icon-btn hover:!text-rose-600"
                title="Làm trống giỏ"
                onClick={() => window.confirm('Làm trống giỏ đề?') && cart.clear()}
              >
                <Trash2 className="h-4 w-4" />
              </button>
            </div>
          )}
        </div>

        {total === 0 ? (
          <div className="flex flex-col items-center gap-2 rounded-xl border border-dashed border-slate-200 py-8 text-center text-sm text-slate-400 dark:border-ink-line">
            <ShoppingBasket className="h-7 w-7 text-slate-300 dark:text-slate-600" />
            Giỏ đề đang trống.
            <span className="text-xs">Tick “Chọn vào đề” trên thẻ câu hỏi, nhập theo ID hoặc sinh theo ma trận.</span>
          </div>
        ) : (
          <DndContext sensors={sensors} collisionDetection={closestCenter} onDragEnd={onDragEnd}>
            <SortableContext items={cart.items.map((q) => q.id)} strategy={verticalListSortingStrategy}>
              <ol className="space-y-1.5">
                {cart.items.map((q, i) => (
                  <CartRow
                    key={q.id}
                    q={q}
                    index={i}
                    onSelect={onSelect}
                    onRemove={() => cart.remove(q.id)}
                    onSwap={() => swap(q)}
                    swapping={swapping === q.id}
                  />
                ))}
              </ol>
            </SortableContext>
          </DndContext>
        )}
      </div>

      {/* Lưu đề */}
      <div className="sticky bottom-0 -mx-4 border-t border-slate-200/80 bg-white/90 px-4 pb-1 pt-3 backdrop-blur dark:border-ink-line/60 dark:bg-ink/90">
        <input
          className="input mb-2"
          placeholder="Tên đề thi (VD: Kiểm tra giữa kì I – Hóa 11)"
          value={cart.title}
          onChange={(e) => cart.setTitle(e.target.value)}
        />
        <button className="btn-primary w-full" onClick={save} disabled={!total || busy === 'save'}>
          {busy === 'save' ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
          Lưu đề thi ({total} câu)
        </button>
      </div>
    </div>
  );
}

function CartRow({
  q,
  index,
  onSelect,
  onRemove,
  onSwap,
  swapping,
}: {
  q: Question;
  index: number;
  onSelect: (q: Question) => void;
  onRemove: () => void;
  onSwap: () => void;
  swapping: boolean;
}) {
  const { attributes, listeners, setNodeRef, setActivatorNodeRef, transform, transition, isDragging } = useSortable({
    id: q.id,
  });
  return (
    <li
      ref={setNodeRef}
      style={{ transform: CSS.Translate.toString(transform), transition }}
      className={cn(
        'group flex items-start gap-2 rounded-lg border border-slate-200/80 bg-white p-2 text-sm dark:border-ink-line/70 dark:bg-ink-card',
        isDragging && 'relative z-10 shadow-lift ring-1 ring-brand-400/50',
      )}
    >
      <button
        ref={setActivatorNodeRef}
        {...attributes}
        {...listeners}
        className="mt-0.5 cursor-grab text-slate-300 hover:text-slate-500 active:cursor-grabbing dark:text-slate-600"
        aria-label="Kéo để sắp xếp"
      >
        <GripVertical className="h-4 w-4" />
      </button>
      <span className="mt-0.5 w-5 shrink-0 text-right text-xs font-semibold text-slate-400">{index + 1}.</span>
      <div className="min-w-0 flex-1 cursor-pointer" onClick={() => onSelect(q)}>
        <div className="flex items-center gap-1.5">
          <span className="smart-id truncate">{q.smart_id}</span>
          <LevelBadge level={q.level} />
          <QTypeBadge qtype={q.qtype} />
        </div>
        <div className="mt-0.5 line-clamp-2 text-xs text-slate-600 dark:text-slate-400">
          <MathText as="span" text={q.content} />
        </div>
      </div>
      <div className="flex shrink-0 flex-col gap-0.5">
        <button
          className={cn('icon-btn h-6 w-6 hover:!text-brand-600', !swapping && 'opacity-60 group-hover:opacity-100')}
          onClick={onSwap}
          disabled={swapping}
          title="Đổi câu tương đương (cùng Dạng bài, mức độ & dạng thức)"
        >
          <RefreshCw className={cn('h-3.5 w-3.5', swapping && 'animate-spin')} />
        </button>
        <button className="icon-btn h-6 w-6 opacity-0 group-hover:opacity-100" onClick={onRemove} title="Bỏ khỏi giỏ">
          <X className="h-3.5 w-3.5" />
        </button>
      </div>
    </li>
  );
}
