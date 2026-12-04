// Import hàng loạt từ Word (.docx) / JSON: tải file -> xem trước & sửa nhanh -> gán hàng loạt -> Import & Cấp Smart ID.
import {
  AlertTriangle,
  CheckCircle2,
  ChevronDown,
  Download,
  FileJson,
  FileText,
  FileUp,
  FolderTree,
  Loader2,
  Pencil,
  RotateCcw,
  Sparkles,
  UploadCloud,
  XCircle,
} from 'lucide-react';
import { useCallback, useEffect, useMemo, useRef, useState, type DragEvent, type ReactNode } from 'react';
import { importsApi } from '../api/imports';
import { taxonomyApi } from '../api/taxonomy';
import CopyButton from '../components/common/CopyButton';
import { FieldProvider } from '../components/editor/FieldContext';
import QuestionPreview, { collectLatexErrors } from '../components/editor/QuestionPreview';
import SmartField from '../components/editor/SmartField';
import TreePathSelect from '../components/editor/TreePathSelect';
import { useToast } from '../context/ToastContext';
import { CATEGORIES, LEVELS, QTYPES } from '../lib/constants';
import { findNode } from '../lib/tree';
import { cn, copyText } from '../lib/utils';
import type { Category, CommitItem, CommitResult, Level, OptionItem, ParsedItem, QType, TreeNode } from '../types';

interface Row {
  key: number;
  include: boolean;
  item: ParsedItem;
  editing: boolean;
  pickNode: boolean;
  error?: string;
}

const SHORT_MAX = 4;

function defaultOptions(qtype: QType, prev: OptionItem[]): OptionItem[] {
  const labels = qtype === 'MCQ' ? ['A', 'B', 'C', 'D'] : ['a', 'b', 'c', 'd'];
  return labels.map((label, i) => ({
    label,
    content: prev[i]?.content ?? '',
    ...(qtype === 'TF' ? { is_true: prev[i]?.is_true ?? false } : {}),
  }));
}

/** Cảnh báo hiện tại của một câu = cảnh báo parser (đã lọc cái đã sửa) + lỗi LaTeX + kiểm tra trực tiếp. */
function liveWarnings(it: ParsedItem, nodeId: number | null): { blocking: string[]; soft: string[] } {
  const blocking: string[] = [];
  const soft: string[] = [];
  if (nodeId == null) blocking.push('Chưa chọn nhánh (Khối/Chương/Bài…) để lưu câu hỏi.');
  if (!it.content.trim()) blocking.push('Đề bài trống.');
  if (it.qtype === 'MCQ') {
    if (it.options.length < 2) blocking.push('Thiếu phương án.');
    if (!it.answer) blocking.push('Chưa có đáp án đúng.');
  }
  if (it.qtype === 'TF' && it.options.length !== 4) blocking.push('Câu Đúng/Sai cần đủ 4 mệnh đề.');
  if (it.qtype === 'SHORT') {
    if (!it.answer.trim()) blocking.push('Thiếu đáp số.');
    else if (it.answer.trim().length > SHORT_MAX) blocking.push(`Đáp số “${it.answer}” dài quá ${SHORT_MAX} ký tự.`);
  }
  // Cảnh báo parser chưa được kiểm tra lại trực tiếp ở trên
  const handled = /(đáp án|đáp số|phương án|mệnh đề|đề bài|ngoặc|dấu \$|LaTeX)/i;
  it.warnings.filter((w) => !handled.test(w)).forEach((w) => soft.push(w));
  it.warnings.filter((w) => /nhận diện qua định dạng/i.test(w)).forEach((w) => soft.push(w));
  collectLatexErrors(it).forEach((e) => soft.push(`LaTeX — ${e}`));
  return { blocking, soft };
}

export default function ImportPage({ onOpenWorkspace }: { onOpenWorkspace: () => void }) {
  return (
    <FieldProvider>
      <ImportInner onOpenWorkspace={onOpenWorkspace} />
    </FieldProvider>
  );
}

function ImportInner({ onOpenWorkspace }: { onOpenWorkspace: () => void }) {
  const { notify } = useToast();
  const [tree, setTree] = useState<TreeNode[]>([]);
  const [samples, setSamples] = useState<string[]>([]);
  const [fileName, setFileName] = useState('');
  const [generalWarnings, setGeneralWarnings] = useState<string[]>([]);
  const [rows, setRows] = useState<Row[]>([]);
  const [parsing, setParsing] = useState(false);
  const [committing, setCommitting] = useState(false);
  const [result, setResult] = useState<CommitResult | null>(null);
  const [dragOver, setDragOver] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);

  // Gán hàng loạt
  const [batchNode, setBatchNode] = useState<number | null>(null);
  const [batchOverride, setBatchOverride] = useState(false);
  const [batchForm, setBatchForm] = useState('');
  const [batchLevel, setBatchLevel] = useState<Level | ''>('');
  const [onlyProblems, setOnlyProblems] = useState(false);

  const loadTree = useCallback(() => taxonomyApi.tree().then((r) => setTree(r.nodes)), []);
  useEffect(() => {
    loadTree().catch((e) => notify((e as Error).message, 'error'));
    importsApi.samples().then(setSamples).catch(() => undefined);
  }, [loadTree, notify]);

  const parseFile = async (file: File) => {
    setParsing(true);
    setResult(null);
    try {
      const r = await importsApi.parse(file);
      setFileName(r.source_name);
      setGeneralWarnings(r.warnings);
      setRows(r.items.map((item, i) => ({ key: i, include: true, item, editing: false, pickNode: false })));
      notify(`Đọc được ${r.items.length} câu hỏi từ “${r.source_name}”.`, r.items.length ? 'success' : 'info');
    } catch (e) {
      notify((e as Error).message, 'error');
    } finally {
      setParsing(false);
    }
  };

  const onDrop = (e: DragEvent) => {
    e.preventDefault();
    setDragOver(false);
    const f = e.dataTransfer.files?.[0];
    if (f) parseFile(f);
  };

  const updateRow = (key: number, patch: Partial<Row>) => setRows((cur) => cur.map((r) => (r.key === key ? { ...r, ...patch } : r)));
  // Sửa trường nào thì gỡ cảnh báo parser tương ứng (các lỗi chặn được kiểm tra lại trực tiếp)
  const updateItem = (key: number, patch: Partial<ParsedItem>) =>
    setRows((cur) =>
      cur.map((r) => {
        if (r.key !== key) return r;
        let warnings = r.item.warnings;
        if ('level' in patch) warnings = warnings.filter((w) => !/mức độ/i.test(w));
        if (patch.solution?.trim()) warnings = warnings.filter((w) => !/lời giải/i.test(w));
        if ('node_id' in patch) warnings = warnings.filter((w) => !/mã nhánh/i.test(w));
        if ('answer' in patch || 'options' in patch) warnings = warnings.filter((w) => !/nhận diện qua định dạng/i.test(w));
        return { ...r, item: { ...r.item, ...patch, warnings }, error: undefined };
      }),
    );

  const effectiveNode = useCallback(
    (r: Row) => (batchOverride ? batchNode ?? r.item.node_id : r.item.node_id ?? batchNode),
    [batchNode, batchOverride],
  );

  const analysed = useMemo(
    () => rows.map((r) => ({ row: r, nodeId: effectiveNode(r), ...liveWarnings(r.item, effectiveNode(r)) })),
    [rows, effectiveNode],
  );
  const included = analysed.filter((a) => a.row.include);
  const blockedCount = included.filter((a) => a.blocking.length).length;
  const softCount = included.filter((a) => !a.blocking.length && a.soft.length).length;
  const visible = onlyProblems ? analysed.filter((a) => a.blocking.length || a.soft.length || a.row.error) : analysed;

  const applyBatch = (what: 'form' | 'level') => {
    setRows((cur) =>
      cur.map((r) =>
        !r.include
          ? r
          : what === 'form'
            ? { ...r, item: { ...r.item, form_name: batchForm.trim() || null } }
            : batchLevel
              ? { ...r, item: { ...r.item, level: batchLevel, warnings: r.item.warnings.filter((w) => !/mức độ/i.test(w)) } }
              : r,
      ),
    );
    notify(what === 'form' ? 'Đã gán Dạng bài cho các câu được chọn.' : 'Đã gán Mức độ cho các câu được chọn.');
  };

  const commit = async () => {
    const ready = included.filter((a) => !a.blocking.length);
    if (!ready.length) return notify('Không có câu nào đủ điều kiện để import.', 'error');
    if (blockedCount && !window.confirm(`${blockedCount} câu còn lỗi chặn sẽ bị bỏ qua. Import ${ready.length} câu còn lại?`)) return;
    const payload: CommitItem[] = ready.map(({ row, nodeId }) => ({
      key: row.key,
      node_id: nodeId!,
      form_name: row.item.form_name?.trim() || null,
      qtype: row.item.qtype,
      level: row.item.level ?? 'TH',
      category: row.item.category ?? (row.item.qtype === 'SHORT' || row.item.qtype === 'ESSAY' ? 'BT' : 'LT'),
      content: row.item.content,
      options: row.item.qtype === 'MCQ' || row.item.qtype === 'TF' ? row.item.options : [],
      answer: row.item.qtype === 'TF' ? '' : row.item.answer.trim(),
      solution: row.item.solution,
      images: row.item.images,
      tags: row.item.tags,
      source: row.item.source || fileName,
      smart_id: row.item.smart_id?.trim() || null,
    }));
    setCommitting(true);
    try {
      const r = await importsApi.commit(payload);
      setResult(r);
      const done = new Set(r.created.map((c) => c.key));
      const errs = new Map(r.errors.map((e) => [e.key, e.message]));
      setRows((cur) => cur.filter((x) => !done.has(x.key)).map((x) => ({ ...x, error: errs.get(x.key) })));
      await loadTree();
      notify(
        `Đã import ${r.created.length} câu và cấp Smart ID.` + (r.errors.length ? `\n${r.errors.length} câu lỗi — xem chi tiết ở từng câu.` : ''),
        r.errors.length ? 'info' : 'success',
      );
    } catch (e) {
      notify((e as Error).message, 'error');
    } finally {
      setCommitting(false);
    }
  };

  const reset = () => {
    setRows([]);
    setFileName('');
    setGeneralWarnings([]);
    setResult(null);
  };

  // ------------------------------------------------------------ UI
  return (
    <div className="scroll-thin h-full overflow-y-auto">
      <div className="mx-auto max-w-6xl px-6 py-6">
        <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
          <div>
            <h1 className="text-xl font-semibold tracking-tight text-slate-900 dark:text-white">Import câu hỏi hàng loạt</h1>
            <p className="text-sm text-slate-500">Từ file Word (.docx) có công thức LaTeX & ảnh nhúng, hoặc file JSON.</p>
          </div>
          {rows.length > 0 && (
            <button className="btn-ghost" onClick={reset}>
              <RotateCcw className="h-4 w-4" /> Chọn file khác
            </button>
          )}
        </div>

        {result && result.created.length > 0 && (
          <div className="card mb-5 border-emerald-300/60 p-4 dark:border-emerald-400/30">
            <div className="flex flex-wrap items-center gap-2">
              <CheckCircle2 className="h-5 w-5 text-emerald-500" />
              <span className="font-semibold text-slate-800 dark:text-slate-100">Đã import {result.created.length} câu hỏi</span>
              <div className="ml-auto flex gap-2">
                <button
                  className="btn-outline text-xs"
                  onClick={async () => (await copyText(result.created.map((c) => c.smart_id).join(', '))) && notify('Đã sao chép danh sách ID.')}
                >
                  Sao chép tất cả ID
                </button>
                <button className="btn-primary text-xs" onClick={onOpenWorkspace}>
                  Xem trong Workspace
                </button>
              </div>
            </div>
            <div className="mt-3 flex flex-wrap gap-1.5">
              {result.created.map((c) => (
                <span key={c.id} className="badge-muted !font-mono">
                  {c.smart_id}
                </span>
              ))}
            </div>
          </div>
        )}

        {rows.length === 0 ? (
          /* ---------------- Bước 1: chọn file ---------------- */
          <div className="grid gap-5 lg:grid-cols-[1fr_340px]">
            <div
              onDragOver={(e) => {
                e.preventDefault();
                setDragOver(true);
              }}
              onDragLeave={() => setDragOver(false)}
              onDrop={onDrop}
              onClick={() => fileRef.current?.click()}
              className={cn(
                'flex cursor-pointer flex-col items-center justify-center gap-3 rounded-2xl border-2 border-dashed px-6 py-16 text-center transition',
                dragOver
                  ? 'border-brand-500 bg-brand-50/60 dark:bg-brand-500/10'
                  : 'border-slate-300 bg-white hover:border-brand-400 dark:border-ink-line dark:bg-ink-card',
              )}
            >
              {parsing ? <Loader2 className="h-10 w-10 animate-spin text-brand-500" /> : <UploadCloud className="h-10 w-10 text-brand-500" />}
              <div className="text-base font-semibold text-slate-800 dark:text-slate-100">
                {parsing ? 'Đang đọc file…' : 'Kéo thả file .docx / .json vào đây'}
              </div>
              <div className="text-sm text-slate-500">hoặc bấm để chọn file từ máy</div>
              <input
                ref={fileRef}
                type="file"
                accept=".docx,.json"
                className="hidden"
                onChange={(e) => {
                  const f = e.target.files?.[0];
                  e.target.value = '';
                  if (f) parseFile(f);
                }}
              />
            </div>

            <div className="space-y-4">
              <div className="card p-4">
                <div className="mb-2 flex items-center gap-2 text-sm font-semibold text-slate-800 dark:text-slate-100">
                  <Sparkles className="h-4 w-4 text-brand-500" /> Dùng thử file mẫu
                </div>
                <p className="mb-3 text-xs text-slate-500">Có sẵn trong thư mục data/samples/.</p>
                <div className="space-y-2">
                  {samples.map((s) => (
                    <div key={s} className="flex items-center gap-2">
                      {s.endsWith('.json') ? <FileJson className="h-4 w-4 text-amber-500" /> : <FileText className="h-4 w-4 text-sky-500" />}
                      <span className="flex-1 truncate font-mono text-xs">{s}</span>
                      <a className="icon-btn" href={importsApi.sampleUrl(s)} download title="Tải file về để xem / chỉnh">
                        <Download className="h-3.5 w-3.5" />
                      </a>
                      <button
                        className="btn-outline !px-2 !py-1 text-xs"
                        disabled={parsing}
                        onClick={async () => {
                          try {
                            await parseFile(await importsApi.fetchSample(s));
                          } catch (e) {
                            notify((e as Error).message, 'error');
                          }
                        }}
                      >
                        <FileUp className="h-3.5 w-3.5" /> Đọc thử
                      </button>
                    </div>
                  ))}
                </div>
              </div>
              <RulesCard />
            </div>
          </div>
        ) : (
          /* ---------------- Bước 2: xem trước & gán hàng loạt ---------------- */
          <>
            <div className="card sticky top-0 z-20 mb-4 space-y-3 p-4 shadow-lift">
              <div className="flex flex-wrap items-center gap-2 text-sm">
                <FileText className="h-4 w-4 text-sky-500" />
                <span className="font-medium text-slate-800 dark:text-slate-100">{fileName}</span>
                <span className="text-slate-400">·</span>
                <span className="text-slate-500">
                  {rows.length} câu · chọn {included.length}
                </span>
                {blockedCount > 0 && <span className="badge bg-rose-50 text-rose-700 ring-rose-600/20 dark:bg-rose-500/10 dark:text-rose-300">{blockedCount} lỗi chặn</span>}
                {softCount > 0 && <span className="badge bg-amber-50 text-amber-700 ring-amber-600/20 dark:bg-amber-500/10 dark:text-amber-300">{softCount} cần xem lại</span>}
                <label className="ml-auto flex items-center gap-1.5 text-xs text-slate-500">
                  <input type="checkbox" checked={onlyProblems} onChange={(e) => setOnlyProblems(e.target.checked)} />
                  Chỉ hiện câu có cảnh báo
                </label>
              </div>

              <div className="grid gap-3 border-t border-slate-100 pt-3 dark:border-ink-line/60 lg:grid-cols-[1fr_auto]">
                <div>
                  <div className="label flex items-center gap-1.5">
                    <FolderTree className="h-3.5 w-3.5" /> Gán hàng loạt vị trí (Khối → Chương → Bài → Dạng → LT/BT)
                  </div>
                  <TreePathSelect tree={tree} value={batchNode} onChange={setBatchNode} />
                  <label className="mt-1.5 flex items-center gap-1.5 text-xs text-slate-500">
                    <input type="checkbox" checked={batchOverride} onChange={(e) => setBatchOverride(e.target.checked)} />
                    Ghi đè cả những câu đã tự nhận nhánh từ file ([Mã nhánh] / [ID])
                  </label>
                </div>
                <div className="flex flex-wrap items-end gap-3">
                  <div>
                    <div className="label">Dạng bài (tạo mới nếu chưa có)</div>
                    <div className="flex gap-1">
                      <input className="input !w-52 !py-1.5" value={batchForm} onChange={(e) => setBatchForm(e.target.value)} placeholder="VD: Hiệu suất phản ứng" />
                      <button className="btn-outline !py-1.5 text-xs" onClick={() => applyBatch('form')}>
                        Gán
                      </button>
                    </div>
                  </div>
                  <div>
                    <div className="label">Mức độ</div>
                    <div className="flex gap-1">
                      <select className="input !w-36 !py-1.5" value={batchLevel} onChange={(e) => setBatchLevel(e.target.value as Level | '')}>
                        <option value="">— Chọn —</option>
                        {LEVELS.map((l) => (
                          <option key={l.value} value={l.value}>
                            {l.label}
                          </option>
                        ))}
                      </select>
                      <button className="btn-outline !py-1.5 text-xs" onClick={() => applyBatch('level')} disabled={!batchLevel}>
                        Gán
                      </button>
                    </div>
                  </div>
                </div>
              </div>

              <div className="flex flex-wrap items-center gap-2 border-t border-slate-100 pt-3 dark:border-ink-line/60">
                <button className="btn-ghost text-xs" onClick={() => setRows((cur) => cur.map((r) => ({ ...r, include: true })))}>
                  Chọn tất cả
                </button>
                <button className="btn-ghost text-xs" onClick={() => setRows((cur) => cur.map((r) => ({ ...r, include: false })))}>
                  Bỏ chọn
                </button>
                <span className="text-xs text-slate-400">
                  Nhánh LT/BT và Dạng bài chưa có sẽ được tạo tự động khi import.
                </span>
                <button className="btn-primary ml-auto" onClick={commit} disabled={committing || !included.length}>
                  {committing ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
                  Import & Cấp Smart ID ({included.length - blockedCount})
                </button>
              </div>
            </div>

            {generalWarnings.length > 0 && (
              <div className="mb-4 rounded-xl border border-amber-300/60 bg-amber-50 p-3 text-sm text-amber-800 dark:border-amber-400/30 dark:bg-amber-500/10 dark:text-amber-200">
                {generalWarnings.map((w) => (
                  <div key={w} className="flex gap-2">
                    <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" /> {w}
                  </div>
                ))}
              </div>
            )}

            <div className="space-y-3">
              {visible.map(({ row, nodeId, blocking, soft }) => (
                <ImportRowCard
                  key={row.key}
                  row={row}
                  tree={tree}
                  nodeId={nodeId}
                  blocking={blocking}
                  soft={soft}
                  onRow={(p) => updateRow(row.key, p)}
                  onItem={(p) => updateItem(row.key, p)}
                />
              ))}
              {visible.length === 0 && <p className="py-10 text-center text-sm text-slate-400">Không có câu nào cần xem lại 🎉</p>}
            </div>
          </>
        )}
      </div>
    </div>
  );
}

// ------------------------------------------------------------ Một câu trong lô
function ImportRowCard({
  row,
  tree,
  nodeId,
  blocking,
  soft,
  onRow,
  onItem,
}: {
  row: Row;
  tree: TreeNode[];
  nodeId: number | null;
  blocking: string[];
  soft: string[];
  onRow: (p: Partial<Row>) => void;
  onItem: (p: Partial<ParsedItem>) => void;
}) {
  const it = row.item;
  const node = nodeId != null ? findNode(tree, nodeId) : null;
  const status = row.error || blocking.length ? 'error' : soft.length ? 'warn' : 'ok';

  const setQtype = (q: QType) =>
    onItem({
      qtype: q,
      options: q === 'MCQ' || q === 'TF' ? defaultOptions(q, it.options) : it.options,
      answer: q === 'TF' ? '' : q === 'MCQ' && !/^[A-D]$/.test(it.answer) ? '' : it.answer,
    });

  return (
    <article
      className={cn(
        'card overflow-hidden transition',
        !row.include && 'opacity-50',
        status === 'error' && row.include && 'border-l-[3px] border-l-rose-500',
        status === 'warn' && row.include && 'border-l-[3px] border-l-amber-400',
        status === 'ok' && row.include && 'border-l-[3px] border-l-emerald-500',
      )}
    >
      <header className="flex flex-wrap items-center gap-2 border-b border-slate-100 bg-slate-50/60 px-4 py-2.5 dark:border-ink-line/60 dark:bg-white/[0.02]">
        <input type="checkbox" checked={row.include} onChange={(e) => onRow({ include: e.target.checked })} title="Đưa câu này vào lô import" />
        <span className="text-sm font-semibold text-slate-800 dark:text-slate-100">Câu {it.index}</span>
        {status === 'ok' && <CheckCircle2 className="h-4 w-4 text-emerald-500" />}
        {status === 'warn' && <AlertTriangle className="h-4 w-4 text-amber-500" />}
        {status === 'error' && <XCircle className="h-4 w-4 text-rose-500" />}

        <MiniSelect value={it.qtype} onChange={(v) => setQtype(v as QType)} items={QTYPES.map((q) => [q.value, q.label])} />
        <MiniSelect value={it.level ?? 'TH'} onChange={(v) => onItem({ level: v as Level })} items={LEVELS.map((l) => [l.value, l.label])} />
        <MiniSelect value={it.category ?? 'LT'} onChange={(v) => onItem({ category: v as Category })} items={CATEGORIES.map((c) => [c.value, c.label])} />

        <input
          className="input !w-56 !py-1 font-mono text-xs uppercase"
          placeholder="Smart ID: tự động cấp"
          value={it.smart_id ?? ''}
          onChange={(e) => onItem({ smart_id: e.target.value.toUpperCase().replace(/[^A-Z0-9-]/g, '') || null })}
          title="Để trống để hệ thống tự cấp Smart ID"
        />

        <div className="ml-auto flex items-center gap-1">
          <button className={cn('btn-ghost !px-2 !py-1 text-xs', row.editing && 'bg-slate-100 dark:bg-white/10')} onClick={() => onRow({ editing: !row.editing })}>
            <Pencil className="h-3.5 w-3.5" /> Sửa nhanh
          </button>
        </div>
      </header>

      <div className="flex flex-wrap items-center gap-2 px-4 pt-2.5 text-xs">
        <FolderTree className="h-3.5 w-3.5 text-slate-400" />
        {node ? (
          <span className="smart-id">{node.path_code}</span>
        ) : (
          <span className="font-medium text-rose-600 dark:text-rose-400">Chưa chọn nhánh</span>
        )}
        {it.form_name && <span className="badge-muted">Dạng: {it.form_name}</span>}
        <button className="inline-flex items-center gap-0.5 font-medium text-brand-600 hover:underline dark:text-brand-300" onClick={() => onRow({ pickNode: !row.pickNode })}>
          Đổi nhánh <ChevronDown className={cn('h-3 w-3 transition', row.pickNode && 'rotate-180')} />
        </button>
      </div>
      {row.pickNode && (
        <div className="space-y-2 px-4 pt-2">
          <TreePathSelect tree={tree} value={it.node_id ?? nodeId} onChange={(v) => onItem({ node_id: v })} compact />
          <div className="flex items-center gap-2">
            <span className="text-xs text-slate-500">Dạng bài:</span>
            <input className="input !w-64 !py-1 text-xs" value={it.form_name ?? ''} onChange={(e) => onItem({ form_name: e.target.value || null })} placeholder="Tạo/tìm Dạng con theo tên (tùy chọn)" />
          </div>
        </div>
      )}

      {(row.error || blocking.length > 0 || soft.length > 0) && (
        <ul className="mx-4 mt-2.5 space-y-0.5 rounded-lg bg-slate-50 px-3 py-2 text-xs dark:bg-white/[0.03]">
          {row.error && <Warn tone="error">Lỗi khi import: {row.error}</Warn>}
          {blocking.map((w) => (
            <Warn key={w} tone="error">
              {w}
            </Warn>
          ))}
          {soft.map((w) => (
            <Warn key={w} tone="warn">
              {w}
            </Warn>
          ))}
        </ul>
      )}

      <div className={cn('grid gap-4 p-4', row.editing && 'lg:grid-cols-2')}>
        {row.editing && <QuickEdit it={it} onItem={onItem} />}
        <QuestionPreview
          data={{ ...it, level: it.level ?? 'TH', category: it.category ?? 'LT' }}
          smartId={it.smart_id ?? undefined}
          showErrors={false}
        />
      </div>
    </article>
  );
}

function QuickEdit({ it, onItem }: { it: ParsedItem; onItem: (p: Partial<ParsedItem>) => void }) {
  const setOpt = (i: number, patch: Partial<OptionItem>) => onItem({ options: it.options.map((o, k) => (k === i ? { ...o, ...patch } : o)) });
  return (
    <div className="space-y-3">
      <div>
        <div className="label">{it.qtype === 'TF' ? 'Phần dẫn chung' : 'Đề bài'}</div>
        <SmartField multiline rows={5} value={it.content} onChange={(v) => onItem({ content: v })} />
      </div>
      {it.qtype === 'MCQ' && (
        <div className="space-y-1.5">
          <div className="label">Phương án (bấm chữ cái = đáp án đúng)</div>
          {it.options.map((o, i) => (
            <div key={i} className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => onItem({ answer: o.label })}
                className={cn(
                  'h-8 w-8 shrink-0 rounded-lg border text-sm font-semibold',
                  it.answer === o.label ? 'border-emerald-500 bg-emerald-500 text-white' : 'border-slate-200 dark:border-ink-line',
                )}
              >
                {o.label}
              </button>
              <SmartField value={o.content} onChange={(v) => setOpt(i, { content: v })} />
            </div>
          ))}
        </div>
      )}
      {it.qtype === 'TF' && (
        <div className="space-y-1.5">
          <div className="label">Mệnh đề</div>
          {it.options.map((o, i) => (
            <div key={i} className="flex items-center gap-2">
              <span className="w-5 text-sm font-semibold text-brand-700 dark:text-brand-300">{o.label})</span>
              <SmartField value={o.content} onChange={(v) => setOpt(i, { content: v })} />
              <button
                type="button"
                onClick={() => setOpt(i, { is_true: !o.is_true })}
                className={cn('w-14 shrink-0 rounded-lg py-1.5 text-xs font-semibold', o.is_true ? 'bg-emerald-500 text-white' : 'bg-rose-100 text-rose-700 dark:bg-rose-500/15 dark:text-rose-300')}
              >
                {o.is_true ? 'Đúng' : 'Sai'}
              </button>
            </div>
          ))}
        </div>
      )}
      {(it.qtype === 'SHORT' || it.qtype === 'ESSAY') && (
        <div>
          <div className="label">{it.qtype === 'SHORT' ? `Đáp số (tối đa ${SHORT_MAX} ký tự)` : 'Đáp số tóm tắt (tùy chọn)'}</div>
          <input
            className={cn('input font-mono', it.qtype === 'SHORT' && it.answer.length > SHORT_MAX && '!border-rose-400')}
            value={it.answer}
            onChange={(e) => onItem({ answer: e.target.value })}
          />
        </div>
      )}
      <div>
        <div className="label">{it.qtype === 'ESSAY' ? 'Hướng dẫn giải & thang điểm' : 'Lời giải'}</div>
        <SmartField multiline rows={4} value={it.solution} onChange={(v) => onItem({ solution: v })} />
      </div>
    </div>
  );
}

function MiniSelect({ value, onChange, items }: { value: string; onChange: (v: string) => void; items: [string, string][] }) {
  return (
    <select className="input !w-auto !py-1 text-xs" value={value} onChange={(e) => onChange(e.target.value)}>
      {items.map(([v, l]) => (
        <option key={v} value={v}>
          {l}
        </option>
      ))}
    </select>
  );
}

function Warn({ tone, children }: { tone: 'error' | 'warn'; children: ReactNode }) {
  return (
    <li className={cn('flex gap-1.5', tone === 'error' ? 'text-rose-600 dark:text-rose-400' : 'text-amber-700 dark:text-amber-300')}>
      {tone === 'error' ? <XCircle className="mt-0.5 h-3.5 w-3.5 shrink-0" /> : <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />}
      <span>{children}</span>
    </li>
  );
}

function RulesCard() {
  const rules = [
    ['Tách câu', '“Câu 1.”, “Câu 2:” … hoặc thẻ [ID: H10-C01-B01-D01-LT-0001]'],
    ['Phần', 'PHẦN I/II/III/IV → Nhiều lựa chọn / Đúng-Sai / Trả lời ngắn / Tự luận'],
    ['Phương án', '“A. B. C. D.” (cùng dòng cách tab, nhiều dòng, hoặc trong bảng); mệnh đề “a) b) c) d)”'],
    ['Đáp án', 'Dòng “Đáp án: B” / “Đáp án: a) Đ b) S…”, hoặc tô đỏ / in đậm / gạch chân phương án đúng'],
    ['Lời giải', 'Sau “Lời giải:”, “Hướng dẫn giải:”, “Hướng dẫn chấm:”'],
    ['Thẻ', '[Mức độ: Vận dụng] [Loại: Bài tập] [Dạng: …] [Mã nhánh: H10-C01-B01] [Dạng thức: Tự luận] [Nguồn: …]'],
    ['Công thức', 'Gõ LaTeX $…$ / $$…$$ / \\ce{…} (Equation của Word chưa hỗ trợ)'],
    ['Ảnh', 'Ảnh nhúng trong Word được trích xuất, nén và gắn đúng vị trí'],
  ];
  return (
    <div className="card p-4">
      <div className="mb-2 text-sm font-semibold text-slate-800 dark:text-slate-100">Quy tắc nhận diện file Word</div>
      <dl className="space-y-1.5 text-xs">
        {rules.map(([k, v]) => (
          <div key={k} className="grid grid-cols-[72px_1fr] gap-2">
            <dt className="font-medium text-slate-500">{k}</dt>
            <dd className="text-slate-600 dark:text-slate-300">{v}</dd>
          </div>
        ))}
      </dl>
      <div className="mt-3 flex items-center gap-1 text-[11px] text-slate-400">
        Mẫu thẻ: <code className="font-mono">[Mức độ: Vận dụng] [Loại: Bài tập]</code>
        <CopyButton text="[Mức độ: Vận dụng] [Loại: Bài tập] [Dạng: ]" />
      </div>
    </div>
  );
}
