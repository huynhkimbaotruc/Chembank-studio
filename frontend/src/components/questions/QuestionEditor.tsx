// Trình soạn thảo câu hỏi chia đôi màn hình: trái nhập liệu, phải xem trước KaTeX trực tiếp.
import { CheckCircle2, ClipboardPaste, Loader2, Wand2 } from 'lucide-react';
import { useEffect, useMemo, useState, type ReactNode } from 'react';
import { questionsApi } from '../../api/questions';
import { taxonomyApi } from '../../api/taxonomy';
import { useToast } from '../../context/ToastContext';
import { CATEGORIES, LEVELS, QTYPES } from '../../lib/constants';
import { findNode, flattenTree } from '../../lib/tree';
import { cn } from '../../lib/utils';
import type { Category, Level, OptionItem, QType, Question, QuestionDetail, QuestionInput, TreeNode } from '../../types';
import Modal from '../common/Modal';
import ChemToolbar from '../editor/ChemToolbar';
import { FieldProvider, useFieldCtx } from '../editor/FieldContext';
import QuestionPreview, { collectLatexErrors } from '../editor/QuestionPreview';
import SmartField from '../editor/SmartField';
import TreePathSelect from '../editor/TreePathSelect';

interface Props {
  open: boolean;
  editing: Question | null;
  defaultNodeId: number | null;
  tree: TreeNode[];
  onClose: () => void;
  onSaved: (q: QuestionDetail) => void;
}

const MCQ_LABELS = ['A', 'B', 'C', 'D'];
const TF_LABELS = ['a', 'b', 'c', 'd'];
const SHORT_MAX = 4;

const QTYPE_HINT: Record<QType, string> = {
  MCQ: '4 phương án A, B, C, D — chọn 1 đáp án đúng',
  TF: '1 phần dẫn chung + 4 mệnh đề a, b, c, d — mỗi mệnh đề Đúng hoặc Sai',
  SHORT: 'Đáp số tối đa 4 ký tự theo phiếu trả lời THPT (VD: 2,24 · -1,5 · 1930)',
  ESSAY: 'Đề bài + hướng dẫn giải chi tiết & thang điểm',
};

function defaultOptions(qtype: QType): OptionItem[] {
  if (qtype === 'MCQ') return MCQ_LABELS.map((label) => ({ label, content: '' }));
  if (qtype === 'TF') return TF_LABELS.map((label) => ({ label, content: '', is_true: false }));
  return [];
}

function Segmented<T extends string>({
  value,
  items,
  onChange,
  disabled,
}: {
  value: T;
  items: { value: T; label: string }[];
  onChange: (v: T) => void;
  disabled?: boolean;
}) {
  return (
    <div className="inline-flex flex-wrap gap-1 rounded-lg bg-slate-100 p-1 dark:bg-white/5">
      {items.map((it) => (
        <button
          key={it.value}
          type="button"
          disabled={disabled}
          onClick={() => onChange(it.value)}
          className={cn(
            'rounded-md px-2.5 py-1 text-xs font-medium transition disabled:cursor-not-allowed',
            value === it.value
              ? 'bg-white text-slate-900 shadow-soft dark:bg-ink-card dark:text-white'
              : 'text-slate-500 hover:text-slate-800 dark:text-slate-400 dark:hover:text-slate-100',
          )}
        >
          {it.label}
        </button>
      ))}
    </div>
  );
}

function Section({ title, hint, children }: { title: string; hint?: ReactNode; children: ReactNode }) {
  return (
    <section>
      <div className="mb-1.5 flex items-baseline justify-between gap-2">
        <span className="label !mb-0">{title}</span>
        {hint && <span className="text-[11px] text-slate-400">{hint}</span>}
      </div>
      {children}
    </section>
  );
}

export default function QuestionEditor(props: Props) {
  // FieldProvider bọc cả modal để toolbar biết ô nào đang được focus
  return (
    <FieldProvider>
      <EditorInner {...props} />
    </FieldProvider>
  );
}

function EditorInner({ open, editing, defaultNodeId, tree, onClose, onSaved }: Props) {
  const { notify } = useToast();
  const { uploading } = useFieldCtx();
  const flat = useMemo(() => flattenTree(tree), [tree]);

  const [nodeId, setNodeId] = useState<number | null>(null);
  const [qtype, setQtype] = useState<QType>('MCQ');
  const [level, setLevel] = useState<Level>('NB');
  const [category, setCategory] = useState<Category>('LT');
  const [content, setContent] = useState('');
  const [options, setOptions] = useState<OptionItem[]>(defaultOptions('MCQ'));
  const [answer, setAnswer] = useState('');
  const [solution, setSolution] = useState('');
  const [images, setImages] = useState<string[]>([]);
  const [tags, setTags] = useState('');
  const [source, setSource] = useState('');
  const [customId, setCustomId] = useState(false);
  const [smartId, setSmartId] = useState('');
  const [previewId, setPreviewId] = useState('');
  const [lockedCategory, setLockedCategory] = useState<Category | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!open) return;
    if (editing) {
      setNodeId(editing.node_id);
      setQtype(editing.qtype);
      setLevel(editing.level);
      setCategory(editing.category);
      setContent(editing.content);
      setOptions(editing.options.length ? editing.options : defaultOptions(editing.qtype));
      setAnswer(editing.answer);
      setSolution(editing.solution);
      setImages(editing.images);
      setTags(editing.tags);
      setSource(editing.source);
      setSmartId(editing.smart_id);
    } else {
      setNodeId(defaultNodeId ?? flat.find((f) => f.node.kind)?.node.id ?? null);
      setQtype('MCQ');
      setLevel('NB');
      setCategory('LT');
      setContent('');
      setOptions(defaultOptions('MCQ'));
      setAnswer('');
      setSolution('');
      setImages([]);
      setTags('');
      setSource('');
      setSmartId('');
    }
    setCustomId(false);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open, editing]);

  // Smart ID kế tiếp + phân loại khóa theo nhánh
  useEffect(() => {
    if (!open || nodeId == null) {
      setPreviewId('');
      return;
    }
    let alive = true;
    taxonomyApi
      .nextSmartId(nodeId)
      .then((r) => {
        if (!alive) return;
        setPreviewId(r.smart_id);
        setLockedCategory(r.category);
        if (r.category) setCategory(r.category);
      })
      .catch(() => alive && setPreviewId(''));
    return () => {
      alive = false;
    };
  }, [open, nodeId]);

  const node = nodeId != null ? findNode(tree, nodeId) : null;
  const isLeaf = !!node && node.children.length === 0;

  const changeQtype = (t: QType) => {
    setQtype(t);
    const shapeOk =
      (t === 'MCQ' && options.length === 4 && options.every((o) => MCQ_LABELS.includes(o.label))) ||
      (t === 'TF' && options.length === 4 && options.every((o) => TF_LABELS.includes(o.label)));
    if (!shapeOk) setOptions(defaultOptions(t));
    if (t === 'TF' || (t === 'MCQ' && !MCQ_LABELS.includes(answer))) setAnswer('');
    if (t === 'SHORT' && answer.length > SHORT_MAX) setAnswer('');
  };

  const setOption = (i: number, patch: Partial<OptionItem>) =>
    setOptions((cur) => cur.map((o, idx) => (idx === i ? { ...o, ...patch } : o)));

  const nodeChanged = editing != null && nodeId !== editing.node_id;
  const displayId = customId ? smartId : editing && !nodeChanged ? editing.smart_id : previewId;

  const previewData = { qtype, level, category, content, options, answer, solution, images };
  const latexErrors = useMemo(
    () => collectLatexErrors({ qtype, content, options, answer, solution }),
    [qtype, content, options, answer, solution],
  );

  // Danh sách vấn đề chặn lưu
  const problems: string[] = [];
  if (nodeId == null) problems.push('Chưa chọn vị trí trên cây phân loại.');
  if (!content.trim()) problems.push('Đề bài đang trống.');
  if (qtype === 'MCQ') {
    if (options.some((o) => !o.content.trim())) problems.push('Còn phương án để trống.');
    if (!answer) problems.push('Chưa chọn đáp án đúng.');
  }
  if (qtype === 'TF' && options.some((o) => !o.content.trim())) problems.push('Còn mệnh đề để trống.');
  if (qtype === 'SHORT') {
    if (!answer.trim()) problems.push('Chưa nhập đáp số.');
    else if (answer.trim().length > SHORT_MAX) problems.push(`Đáp số tối đa ${SHORT_MAX} ký tự.`);
  }

  const submit = async () => {
    if (problems.length) return notify(problems.join('\n'), 'error');
    if (uploading) return notify('Đang tải ảnh lên, vui lòng đợi…', 'info');
    if (latexErrors.length && !window.confirm(`Còn ${latexErrors.length} lỗi cú pháp LaTeX. Vẫn lưu?`)) return;
    const payload: QuestionInput = {
      node_id: nodeId!,
      qtype,
      level,
      category,
      content,
      options: qtype === 'MCQ' || qtype === 'TF' ? options : [],
      answer: qtype === 'TF' ? '' : answer.trim(),
      solution,
      images,
      tags,
      source,
      smart_id: customId ? smartId.trim().toUpperCase() : null,
    };
    setBusy(true);
    try {
      const saved = editing ? await questionsApi.update(editing.id, payload) : await questionsApi.create(payload);
      notify(`${editing ? 'Đã cập nhật' : 'Đã thêm'} câu hỏi ${saved.smart_id}`);
      onSaved(saved);
      onClose();
    } catch (e) {
      notify((e as Error).message, 'error');
    } finally {
      setBusy(false);
    }
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      size="full"
      bodyClassName="grid min-h-0 flex-1 grid-cols-1 lg:grid-cols-2"
      title={editing ? `Sửa câu hỏi ${editing.smart_id}` : 'Thêm câu hỏi mới'}
      footer={
        <>
          <span className="mr-auto flex items-center gap-1.5 text-xs text-slate-500">
            <ClipboardPaste className="h-3.5 w-3.5" />
            Dán ảnh bằng <kbd className="rounded border px-1 font-mono dark:border-ink-line">Ctrl/⌘+V</kbd> hoặc kéo thả file ảnh vào ô Đề bài / Lời giải
            {uploading > 0 && (
              <span className="ml-2 inline-flex items-center gap-1 text-brand-600">
                <Loader2 className="h-3.5 w-3.5 animate-spin" /> Đang tải {uploading} ảnh…
              </span>
            )}
          </span>
          <button className="btn-ghost" onClick={onClose}>
            Hủy
          </button>
          <button className="btn-primary" onClick={submit} disabled={busy}>
            {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <CheckCircle2 className="h-4 w-4" />}
            {editing ? 'Lưu thay đổi' : 'Thêm câu hỏi'}
          </button>
        </>
      }
    >
      {/* ================= TRÁI: NHẬP LIỆU ================= */}
      <div className="scroll-thin min-h-0 overflow-y-auto border-r border-slate-100 dark:border-ink-line/60">
        <div className="sticky top-0 z-10 bg-white/90 px-5 pb-2 pt-3 backdrop-blur dark:bg-ink-card/90">
          <ChemToolbar />
        </div>
        <div className="space-y-5 px-5 pb-6 pt-2">
          <Section title="Vị trí trên cây phân loại" hint={!isLeaf && node ? 'Nên chọn đến cấp Lý thuyết/Bài tập' : undefined}>
            <TreePathSelect tree={tree} value={nodeId} onChange={setNodeId} />
            <div className="mt-2 flex flex-wrap items-center gap-3 rounded-lg border border-dashed border-slate-200 px-3 py-2 dark:border-ink-line">
              <Wand2 className="h-4 w-4 text-brand-500" />
              {customId ? (
                <input
                  className="input !w-72 !py-1 font-mono uppercase"
                  value={smartId}
                  onChange={(e) => setSmartId(e.target.value.toUpperCase().replace(/[^A-Z0-9-]/g, ''))}
                />
              ) : (
                <span className="smart-id text-sm">{displayId || '—'}</span>
              )}
              <span className="text-xs text-slate-400">
                {customId ? '(ID tùy chỉnh)' : editing && !nodeChanged ? '(giữ nguyên)' : '(tự động cấp khi lưu)'}
              </span>
              <label className="ml-auto flex items-center gap-1.5 text-xs text-slate-600 dark:text-slate-300">
                <input
                  type="checkbox"
                  checked={customId}
                  onChange={(e) => {
                    setCustomId(e.target.checked);
                    if (e.target.checked && !smartId) setSmartId(previewId);
                  }}
                />
                Tùy chỉnh ID
              </label>
            </div>
          </Section>

          <div className="grid gap-4 xl:grid-cols-[auto_1fr]">
            <Section title="Dạng thức">
              <Segmented value={qtype} items={QTYPES.map((t) => ({ value: t.value, label: t.label }))} onChange={changeQtype} />
              <p className="mt-1 text-[11px] text-slate-400">{QTYPE_HINT[qtype]}</p>
            </Section>
            <div className="flex flex-wrap gap-5">
              <Section title="Mức độ">
                <Segmented value={level} items={LEVELS.map((l) => ({ value: l.value, label: l.label }))} onChange={setLevel} />
              </Section>
              <Section title={lockedCategory ? 'Phân loại (theo nhánh)' : 'Phân loại'}>
                <Segmented
                  value={category}
                  items={CATEGORIES.map((c) => ({ value: c.value, label: c.label }))}
                  onChange={setCategory}
                  disabled={!!lockedCategory}
                />
              </Section>
            </div>
          </div>

          <Section title={qtype === 'TF' ? 'Phần dẫn chung' : 'Đề bài'} hint="$…$ công thức · \ce{…} chất hóa học · Ctrl+V dán ảnh">
            <SmartField multiline rows={6} value={content} onChange={setContent} placeholder="VD: Cho phản ứng $\ce{N2 + 3H2 <=> 2NH3}$ …" />
          </Section>

          {qtype === 'MCQ' && (
            <Section title="Phương án" hint="Bấm chữ cái để chọn đáp án đúng">
              <div className="space-y-2">
                {options.map((o, i) => (
                  <div key={o.label} className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => setAnswer(o.label)}
                      className={cn(
                        'flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border text-sm font-semibold transition',
                        answer === o.label
                          ? 'border-emerald-500 bg-emerald-500 text-white shadow-soft'
                          : 'border-slate-200 text-slate-600 hover:border-emerald-400 dark:border-ink-line dark:text-slate-300',
                      )}
                      title="Đặt làm đáp án đúng"
                    >
                      {o.label}
                    </button>
                    <SmartField value={o.content} onChange={(v) => setOption(i, { content: v })} placeholder={`Phương án ${o.label}`} />
                  </div>
                ))}
              </div>
            </Section>
          )}

          {qtype === 'TF' && (
            <Section title="4 mệnh đề" hint="Bấm để đổi Đúng / Sai">
              <div className="space-y-2">
                {options.map((o, i) => (
                  <div key={o.label} className="flex items-center gap-2">
                    <span className="w-6 shrink-0 text-center text-sm font-semibold text-brand-700 dark:text-brand-300">{o.label})</span>
                    <SmartField value={o.content} onChange={(v) => setOption(i, { content: v })} placeholder={`Mệnh đề ${o.label}`} />
                    <button
                      type="button"
                      onClick={() => setOption(i, { is_true: !o.is_true })}
                      className={cn(
                        'w-16 shrink-0 rounded-lg py-2 text-xs font-semibold transition',
                        o.is_true ? 'bg-emerald-500 text-white' : 'bg-rose-100 text-rose-700 dark:bg-rose-500/15 dark:text-rose-300',
                      )}
                    >
                      {o.is_true ? 'Đúng' : 'Sai'}
                    </button>
                  </div>
                ))}
              </div>
            </Section>
          )}

          {qtype === 'SHORT' && (
            <Section title="Đáp số" hint={`${answer.trim().length}/${SHORT_MAX} ký tự`}>
              <div className="flex items-center gap-3">
                <input
                  className={cn(
                    'input !w-40 text-center font-mono text-lg tracking-[0.3em]',
                    answer.trim().length > SHORT_MAX && '!border-rose-400',
                  )}
                  maxLength={SHORT_MAX}
                  value={answer}
                  onChange={(e) => setAnswer(e.target.value.replace(/\s/g, ''))}
                  placeholder="2,24"
                />
                <div className="flex gap-1">
                  {Array.from({ length: SHORT_MAX }).map((_, i) => (
                    <span
                      key={i}
                      className="flex h-9 w-8 items-center justify-center rounded-md border border-slate-300 font-mono text-sm dark:border-ink-line"
                    >
                      {answer[i] ?? ''}
                    </span>
                  ))}
                </div>
                <span className="text-[11px] text-slate-400">Ô phiếu trả lời</span>
              </div>
            </Section>
          )}

          {qtype === 'ESSAY' && (
            <Section title="Đáp số tóm tắt (tùy chọn)">
              <SmartField value={answer} onChange={setAnswer} placeholder="VD: a) V = 4,958 L; b) m = 43,0 g" />
            </Section>
          )}

          <Section title={qtype === 'ESSAY' ? 'Hướng dẫn giải chi tiết & thang điểm' : 'Lời giải chi tiết'} hint="Hỗ trợ ảnh, công thức">
            <SmartField
              multiline
              rows={qtype === 'ESSAY' ? 10 : 7}
              value={solution}
              onChange={setSolution}
              placeholder={qtype === 'ESSAY' ? 'Ý a) … (0,5 điểm)\nÝ b) … (1,0 điểm)' : 'Trình bày lời giải…'}
            />
          </Section>

          <div className="grid grid-cols-2 gap-3">
            <Section title="Từ khóa (tags)">
              <input className="input" value={tags} onChange={(e) => setTags(e.target.value)} placeholder="pH, cân bằng" />
            </Section>
            <Section title="Nguồn">
              <input className="input" value={source} onChange={(e) => setSource(e.target.value)} placeholder="Đề THPT 2025…" />
            </Section>
          </div>

          {images.length > 0 && (
            <Section title="Ảnh đính kèm (cũ)">
              <div className="flex flex-wrap gap-2">
                {images.map((img) => (
                  <button
                    key={img}
                    type="button"
                    className="rounded border px-2 py-1 font-mono text-xs hover:border-rose-400 dark:border-ink-line"
                    onClick={() => setImages((cur) => cur.filter((x) => x !== img))}
                    title="Bỏ ảnh"
                  >
                    {img} ×
                  </button>
                ))}
              </div>
            </Section>
          )}
        </div>
      </div>

      {/* ================= PHẢI: XEM TRƯỚC ================= */}
      <div className="scroll-thin min-h-0 overflow-y-auto bg-slate-50/70 px-6 py-5 dark:bg-ink/50">
        <div className="mb-3 flex items-center justify-between">
          <span className="label !mb-0">Xem trước trực tiếp</span>
          {node && <span className="truncate text-[11px] text-slate-400">{node.path_code}</span>}
        </div>
        <QuestionPreview data={previewData} smartId={displayId} />
        {problems.length > 0 && (
          <ul className="mt-4 space-y-1 text-xs text-slate-500">
            {problems.map((p) => (
              <li key={p}>• {p}</li>
            ))}
          </ul>
        )}
      </div>
    </Modal>
  );
}
