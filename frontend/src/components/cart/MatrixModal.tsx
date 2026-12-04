// Cách 3 — Sinh đề tự động theo ma trận: mỗi dòng = Nhánh (Chương/Bài/Dạng/LT-BT) × Mức độ × Dạng thức × Số câu.
import { AlertTriangle, Copy, Grid3x3, Loader2, Plus, Sparkles, Trash2 } from 'lucide-react';
import { useEffect, useMemo, useRef, useState } from 'react';
import { examsApi } from '../../api/exams';
import { useCart } from '../../context/CartContext';
import { useToast } from '../../context/ToastContext';
import { CATEGORIES, LEVELS, QTYPES, TREE_LEVEL_LABELS } from '../../lib/constants';
import { cn } from '../../lib/utils';
import type { Category, Level, MatrixRow, MatrixRowResult, QType, TreeNode } from '../../types';
import Modal from '../common/Modal';

interface Props {
  open: boolean;
  onClose: () => void;
  tree: TreeNode[];
  defaultNodeId: number | null;
}

interface Row {
  key: number;
  node_id: number | null;
  category: Category | null;
  level: Level | null;
  qtype: QType | null;
  count: number;
}

const STORE = 'chembank.matrix.v1';
let keySeq = 1;
const newRow = (node_id: number | null, patch: Partial<Row> = {}): Row => ({
  key: keySeq++,
  node_id,
  category: null,
  level: null,
  qtype: 'MCQ',
  count: 1,
  ...patch,
});

function loadRows(): Row[] {
  try {
    const raw = JSON.parse(localStorage.getItem(STORE) ?? '[]');
    if (Array.isArray(raw)) return raw.map((r: Omit<Row, 'key'>) => newRow(r.node_id, r));
  } catch {
    /* ignore */
  }
  return [];
}

function flatten(nodes: TreeNode[], depth = 0, out: { node: TreeNode; depth: number }[] = []) {
  for (const n of nodes) {
    out.push({ node: n, depth });
    flatten(n.children, depth + 1, out);
  }
  return out;
}

export default function MatrixModal({ open, onClose, tree, defaultNodeId }: Props) {
  const cart = useCart();
  const { notify } = useToast();
  const [rows, setRows] = useState<Row[]>(loadRows);
  const [mode, setMode] = useState<'replace' | 'append'>('replace');
  const [available, setAvailable] = useState<Record<number, number>>({});
  const [results, setResults] = useState<Record<number, MatrixRowResult> | null>(null);
  const [busy, setBusy] = useState(false);
  const flat = useMemo(() => flatten(tree), [tree]);
  const byId = useMemo(() => new Map(flat.map((f) => [f.node.id, f])), [flat]);

  useEffect(() => {
    localStorage.setItem(STORE, JSON.stringify(rows.map(({ key: _k, ...r }) => r)));
  }, [rows]);

  useEffect(() => {
    if (open && rows.length === 0) setRows([newRow(defaultNodeId)]);
    if (open) setResults(null);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open]);

  const valid = rows.filter((r) => r.node_id != null && byId.has(r.node_id));
  const toApi = (r: Row): MatrixRow => ({
    node_id: r.node_id as number,
    category: r.category,
    level: r.level,
    qtype: r.qtype,
    count: r.count,
  });
  const excludeIds = mode === 'append' ? cart.items.map((q) => q.id) : [];

  // Số câu có sẵn cho từng dòng (cập nhật sau 300ms khi sửa ma trận)
  const sig = JSON.stringify([valid.map(toApi), excludeIds]);
  const timer = useRef<number>();
  useEffect(() => {
    if (!open) return;
    window.clearTimeout(timer.current);
    timer.current = window.setTimeout(async () => {
      if (!valid.length) return setAvailable({});
      try {
        const r = await examsApi.matrixAvailability(valid.map(toApi), excludeIds);
        setAvailable(Object.fromEntries(valid.map((row, i) => [row.key, r.available[i]])));
      } catch {
        /* bỏ qua: chỉ là thông tin phụ */
      }
    }, 300);
    return () => window.clearTimeout(timer.current);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sig, open]);

  const patch = (key: number, p: Partial<Row>) => {
    setRows((cur) => cur.map((r) => (r.key === key ? { ...r, ...p } : r)));
    setResults(null);
  };

  const totals = useMemo(() => {
    const byType: Record<string, number> = {};
    const byLevel: Record<string, number> = {};
    let sum = 0;
    for (const r of valid) {
      sum += r.count;
      byType[r.qtype ?? '*'] = (byType[r.qtype ?? '*'] ?? 0) + r.count;
      byLevel[r.level ?? '*'] = (byLevel[r.level ?? '*'] ?? 0) + r.count;
    }
    return { sum, byType, byLevel };
  }, [valid]);

  const generate = async () => {
    if (!valid.length) return;
    if (mode === 'replace' && cart.items.length && !window.confirm(`Thay ${cart.items.length} câu đang có trong giỏ bằng đề mới sinh?`))
      return;
    setBusy(true);
    try {
      const r = await examsApi.matrixGenerate(valid.map(toApi), cart.preferLeastUsed, excludeIds);
      if (mode === 'replace') cart.setItems(r.questions);
      else cart.addMany(r.questions);
      setResults(Object.fromEntries(valid.map((row, i) => [row.key, r.rows[i]])));
      const short = r.rows.filter((x) => x.picked < x.requested);
      notify(
        `Đã sinh ${r.questions.length}/${totals.sum} câu vào giỏ đề.` +
          (short.length ? `\n${short.length} dòng ma trận không đủ câu — xem cột “Đã bốc”.` : ''),
        short.length ? 'info' : 'success',
      );
    } catch (e) {
      notify((e as Error).message, 'error');
    } finally {
      setBusy(false);
    }
  };

  const nodeLabel = (id: number | null) => {
    const f = id != null ? byId.get(id) : undefined;
    return f ? f.node.path_code : '';
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      size="xl"
      title={
        <span className="inline-flex items-center gap-2">
          <Grid3x3 className="h-4 w-4 text-brand-600 dark:text-brand-300" /> Sinh đề tự động theo ma trận
        </span>
      }
      footer={
        <>
          <label className="mr-auto inline-flex cursor-pointer items-center gap-2 text-sm text-slate-600 dark:text-slate-300">
            <input
              type="checkbox"
              checked={cart.preferLeastUsed}
              onChange={(e) => cart.setPreferLeastUsed(e.target.checked)}
            />
            Ưu tiên câu ít dùng nhất
          </label>
          <div className="flex rounded-lg border border-slate-200 p-0.5 text-xs dark:border-ink-line">
            {(['replace', 'append'] as const).map((m) => (
              <button
                key={m}
                onClick={() => setMode(m)}
                className={cn(
                  'rounded-md px-2.5 py-1 font-medium',
                  mode === m ? 'bg-brand-600 text-white' : 'text-slate-500 hover:text-slate-800 dark:text-slate-400',
                )}
              >
                {m === 'replace' ? 'Thay giỏ hiện tại' : 'Thêm vào giỏ'}
              </button>
            ))}
          </div>
          <button className="btn-ghost" onClick={onClose}>
            Đóng
          </button>
          <button className="btn-primary" onClick={generate} disabled={busy || !valid.length || totals.sum === 0}>
            {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
            Sinh đề ({totals.sum} câu)
          </button>
        </>
      }
    >
      <p className="mb-3 text-xs text-slate-500 dark:text-slate-400">
        Chọn nhánh ở bất kỳ cấp nào (Khối → Chương → Bài → Dạng → LT/BT) — câu hỏi được bốc trong cả nhánh con. Câu đã
        bốc ở dòng trên không bị bốc lại ở dòng dưới. Ma trận được ghi nhớ cho lần sau.
      </p>
      <div className="overflow-x-auto">
        <table className="w-full min-w-[860px] text-sm">
          <thead>
            <tr className="text-left text-[11px] uppercase tracking-wide text-slate-500">
              <th className="w-8 py-2">#</th>
              <th className="py-2">Chương / Bài / Dạng</th>
              <th className="w-28 py-2">LT / BT</th>
              <th className="w-32 py-2">Mức độ</th>
              <th className="w-36 py-2">Dạng thức</th>
              <th className="w-20 py-2">Số câu</th>
              <th className="w-24 py-2 text-right">Có sẵn</th>
              {results && <th className="w-20 py-2 text-right">Đã bốc</th>}
              <th className="w-16" />
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 dark:divide-ink-line/50">
            {rows.map((r, i) => {
              const av = available[r.key];
              const res = results?.[r.key];
              const short = av != null && r.count > av;
              return (
                <tr key={r.key} className="align-middle">
                  <td className="py-1.5 text-xs font-semibold text-slate-400">{i + 1}</td>
                  <td className="py-1.5 pr-2">
                    <select
                      className={cn('input !py-1.5 text-[13px]', r.node_id == null && 'text-slate-400')}
                      value={r.node_id ?? ''}
                      onChange={(e) => {
                        const id = e.target.value ? Number(e.target.value) : null;
                        const kind = id != null ? byId.get(id)?.node.kind : null;
                        patch(r.key, { node_id: id, ...(kind ? { category: kind as Category } : {}) });
                      }}
                      title={nodeLabel(r.node_id)}
                    >
                      <option value="">— Chọn nhánh —</option>
                      {flat.map(({ node, depth }) => (
                        <option key={node.id} value={node.id}>
                          {'   '.repeat(depth)}
                          {node.code} · {node.name} ({node.question_count}) — {TREE_LEVEL_LABELS[node.level]}
                        </option>
                      ))}
                    </select>
                  </td>
                  <td className="py-1.5 pr-2">
                    <select
                      className="input !py-1.5 text-[13px]"
                      value={r.category ?? ''}
                      onChange={(e) => patch(r.key, { category: (e.target.value || null) as Category | null })}
                    >
                      <option value="">LT + BT</option>
                      {CATEGORIES.map((c) => (
                        <option key={c.value} value={c.value}>
                          {c.label}
                        </option>
                      ))}
                    </select>
                  </td>
                  <td className="py-1.5 pr-2">
                    <select
                      className="input !py-1.5 text-[13px]"
                      value={r.level ?? ''}
                      onChange={(e) => patch(r.key, { level: (e.target.value || null) as Level | null })}
                    >
                      <option value="">Mọi mức độ</option>
                      {LEVELS.map((l) => (
                        <option key={l.value} value={l.value}>
                          {l.label}
                        </option>
                      ))}
                    </select>
                  </td>
                  <td className="py-1.5 pr-2">
                    <select
                      className="input !py-1.5 text-[13px]"
                      value={r.qtype ?? ''}
                      onChange={(e) => patch(r.key, { qtype: (e.target.value || null) as QType | null })}
                    >
                      <option value="">Mọi dạng thức</option>
                      {QTYPES.map((t) => (
                        <option key={t.value} value={t.value}>
                          {t.label}
                        </option>
                      ))}
                    </select>
                  </td>
                  <td className="py-1.5 pr-2">
                    <input
                      type="number"
                      min={0}
                      max={200}
                      className={cn('input !py-1.5 text-[13px]', short && '!border-amber-400')}
                      value={r.count}
                      onChange={(e) => patch(r.key, { count: Math.max(0, Math.min(200, Number(e.target.value) || 0)) })}
                    />
                  </td>
                  <td className="py-1.5 text-right text-xs">
                    {r.node_id == null ? (
                      <span className="text-slate-300">—</span>
                    ) : av == null ? (
                      <Loader2 className="ml-auto h-3.5 w-3.5 animate-spin text-slate-300" />
                    ) : (
                      <span
                        className={cn(
                          'font-semibold',
                          short ? 'text-amber-600 dark:text-amber-300' : 'text-slate-600 dark:text-slate-300',
                        )}
                        title={short ? 'Không đủ câu trong ngân hàng' : undefined}
                      >
                        {short && <AlertTriangle className="mr-1 inline h-3 w-3" />}
                        {av} câu
                      </span>
                    )}
                  </td>
                  {results && (
                    <td className="py-1.5 text-right text-xs font-semibold">
                      {res ? (
                        <span
                          className={
                            res.picked < res.requested
                              ? 'text-rose-600 dark:text-rose-300'
                              : 'text-emerald-600 dark:text-emerald-300'
                          }
                        >
                          {res.picked}/{res.requested}
                        </span>
                      ) : (
                        '—'
                      )}
                    </td>
                  )}
                  <td className="py-1.5 text-right">
                    <button className="icon-btn" title="Nhân bản dòng" onClick={() => setRows((cur) => {
                      const idx = cur.findIndex((x) => x.key === r.key);
                      const copy = newRow(r.node_id, { category: r.category, level: r.level, qtype: r.qtype, count: r.count });
                      return [...cur.slice(0, idx + 1), copy, ...cur.slice(idx + 1)];
                    })}>
                      <Copy className="h-3.5 w-3.5" />
                    </button>
                    <button
                      className="icon-btn hover:!text-rose-600"
                      title="Xóa dòng"
                      onClick={() => setRows((cur) => cur.filter((x) => x.key !== r.key))}
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      <div className="mt-3 flex flex-wrap items-center gap-2">
        <button
          className="btn-outline !py-1 text-xs"
          onClick={() => setRows((cur) => [...cur, newRow(cur[cur.length - 1]?.node_id ?? defaultNodeId, { qtype: cur[cur.length - 1]?.qtype ?? 'MCQ' })])}
        >
          <Plus className="h-3.5 w-3.5" /> Thêm dòng
        </button>
        {rows.length > 0 && (
          <button
            className="btn-ghost !py-1 text-xs"
            onClick={() => window.confirm('Xóa toàn bộ ma trận?') && setRows([newRow(defaultNodeId)])}
          >
            Làm lại
          </button>
        )}
        <div className="ml-auto flex flex-wrap gap-1.5 text-[11px]">
          {QTYPES.map((t) =>
            totals.byType[t.value] ? (
              <span key={t.value} className="badge-muted">
                {t.label}: <b>{totals.byType[t.value]}</b>
              </span>
            ) : null,
          )}
          {LEVELS.map((l) =>
            totals.byLevel[l.value] ? (
              <span key={l.value} className="badge-muted">
                {l.short}: <b>{totals.byLevel[l.value]}</b>
              </span>
            ) : null,
          )}
        </div>
      </div>
    </Modal>
  );
}
