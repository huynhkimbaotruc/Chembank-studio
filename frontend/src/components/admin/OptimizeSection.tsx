import { Database, ImageDown, Loader2, RotateCcw, ScanSearch, Trash2, Wand2 } from 'lucide-react';
import { useState } from 'react';
import { adminApi, formatBytes, waitJob } from '../../api/admin';
import { useToast } from '../../context/ToastContext';
import { cn } from '../../lib/utils';
import type { AdminStats, DbOptimizeResult, ImageOptimizeResult, Job, OrphanScan } from '../../types';

const fmt = (n: number) => n.toLocaleString('vi-VN');

function Progress({ job }: { job: Job<unknown> }) {
  const p = job.total ? Math.round((job.done / job.total) * 100) : null;
  return (
    <div className="mt-3">
      <div className="h-1.5 overflow-hidden rounded-full bg-slate-100 dark:bg-white/5">
        <div
          className={cn('h-full rounded-full bg-brand-600 transition-all dark:bg-brand-400', p == null && 'w-1/3 animate-pulse')}
          style={p != null ? { width: `${p}%` } : undefined}
        />
      </div>
      <div className="mt-1 text-xs text-slate-500 dark:text-slate-400">
        {job.message || 'Đang xử lý…'} · {job.elapsed}s
      </div>
    </div>
  );
}

function Head({ icon: Icon, title, sub }: { icon: typeof Database; title: string; sub: string }) {
  return (
    <div className="mb-3 flex gap-3">
      <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-brand-50 text-brand-700 dark:bg-brand-500/15 dark:text-brand-300">
        <Icon className="h-[18px] w-[18px]" />
      </div>
      <div>
        <h3 className="text-sm font-semibold text-slate-900 dark:text-white">{title}</h3>
        <p className="text-xs text-slate-500 dark:text-slate-400">{sub}</p>
      </div>
    </div>
  );
}

export default function OptimizeSection({ stats, onChanged }: { stats: AdminStats; onChanged: () => void }) {
  const { notify } = useToast();
  const [maxWidth, setMaxWidth] = useState(1200);
  const [imgJob, setImgJob] = useState<Job<ImageOptimizeResult> | null>(null);
  const [imgRes, setImgRes] = useState<ImageOptimizeResult | null>(null);
  const [dbJob, setDbJob] = useState<Job<DbOptimizeResult> | null>(null);
  const [dbRes, setDbRes] = useState<DbOptimizeResult | null>(null);
  const [scan, setScan] = useState<OrphanScan | null>(null);
  const [picked, setPicked] = useState<Set<string>>(new Set());
  const [busy, setBusy] = useState<string | null>(null);

  const runImages = async (dry: boolean) => {
    if (!dry && !window.confirm(`Nén và ghi đè toàn bộ ảnh đang dùng (thu nhỏ ảnh rộng hơn ${maxWidth}px)?\nNên tải bản Sao lưu toàn hệ thống trước.`)) return;
    setImgRes(null);
    try {
      const res = await waitJob(await adminApi.optimizeImages(dry, maxWidth), setImgJob);
      setImgRes(res);
      if (!dry) {
        notify(`Đã nén ${fmt(res.changed)} ảnh, tiết kiệm ${formatBytes(res.saved)}.`);
        onChanged();
      }
    } catch (e) {
      notify((e as Error).message, 'error');
    } finally {
      setImgJob(null);
    }
  };

  const runDb = async () => {
    setDbRes(null);
    try {
      const res = await waitJob(await adminApi.optimizeDb(), setDbJob);
      setDbRes(res);
      notify('Đã chống phân mảnh & tối ưu CSDL.');
      onChanged();
    } catch (e) {
      notify((e as Error).message, 'error');
    } finally {
      setDbJob(null);
    }
  };

  const doScan = async () => {
    setBusy('scan');
    try {
      const s = await adminApi.orphans();
      setScan(s);
      setPicked(new Set(s.orphans.map((o) => o.name)));
    } catch (e) {
      notify((e as Error).message, 'error');
    } finally {
      setBusy(null);
    }
  };

  const trashPicked = async () => {
    if (!picked.size) return;
    setBusy('trash');
    try {
      const r = await adminApi.deleteOrphans([...picked]);
      notify(`Đã chuyển ${fmt(r.moved)} ảnh (${formatBytes(r.size)}) vào thùng rác.${r.skipped.length ? ` Bỏ qua ${r.skipped.length} ảnh vừa được dùng.` : ''}`);
      await doScan();
      onChanged();
    } catch (e) {
      notify((e as Error).message, 'error');
    } finally {
      setBusy(null);
    }
  };

  const trashAction = async (kind: 'restore' | 'empty') => {
    if (kind === 'empty' && !window.confirm(`Xóa vĩnh viễn ${stats.storage.trash_count} ảnh trong thùng rác? Không thể hoàn tác.`)) return;
    setBusy(kind);
    try {
      if (kind === 'restore') {
        const r = await adminApi.restoreTrash();
        notify(`Đã khôi phục ${r.restored} ảnh.`);
      } else {
        const r = await adminApi.emptyTrash();
        notify(`Đã xóa vĩnh viễn ${r.deleted} ảnh (${formatBytes(r.size)}).`);
      }
      setScan(null);
      onChanged();
    } catch (e) {
      notify((e as Error).message, 'error');
    } finally {
      setBusy(null);
    }
  };

  const toggle = (name: string) =>
    setPicked((cur) => {
      const n = new Set(cur);
      if (n.has(name)) n.delete(name);
      else n.add(name);
      return n;
    });

  const db = stats.db;

  return (
    <div className="grid gap-4 lg:grid-cols-2">
      {/* ---------------- nén ảnh */}
      <section className="card p-5">
        <Head icon={ImageDown} title="Nén ảnh hàng loạt" sub="Thu nhỏ ảnh quá rộng, nén thông minh (PNG bảng màu cho sơ đồ, JPEG cho ảnh chụp), tự cập nhật đường dẫn trong CSDL." />
        <div className="flex flex-wrap items-end gap-2">
          <div>
            <label className="label" htmlFor="max-width">Chiều rộng tối đa</label>
            <select id="max-width" className="input w-56" value={maxWidth} onChange={(e) => setMaxWidth(Number(e.target.value))}>
              <option value={1000}>1000 px</option>
              <option value={1200}>1200 px (khuyên dùng)</option>
              <option value={1600}>1600 px</option>
              <option value={2000}>2000 px</option>
            </select>
          </div>
          <button className="btn-outline" disabled={!!imgJob} onClick={() => runImages(true)}>
            <ScanSearch className="h-4 w-4" /> Thử (không ghi)
          </button>
          <button className="btn-primary" disabled={!!imgJob} onClick={() => runImages(false)}>
            {imgJob ? <Loader2 className="h-4 w-4 animate-spin" /> : <Wand2 className="h-4 w-4" />} Nén ngay
          </button>
        </div>
        <p className="mt-2 text-xs text-slate-500 dark:text-slate-400">
          1200 px ≈ 250 dpi khi in rộng 12 cm trong Word — vẫn sắc nét. Chỉ ghi đè khi tiết kiệm ≥ 10% hoặc ảnh được thu nhỏ.
        </p>
        {imgJob && <Progress job={imgJob} />}
        {imgRes && (
          <div className="mt-3 rounded-lg border border-slate-200 p-3 text-sm dark:border-ink-line">
            <div className="font-medium text-slate-800 dark:text-slate-100">
              {imgRes.dry_run ? 'Dự kiến: ' : 'Kết quả: '}
              {fmt(imgRes.changed)}/{fmt(imgRes.scanned)} ảnh · {formatBytes(imgRes.before)} → {formatBytes(imgRes.after)}
              <span className="ml-1 text-emerald-600 dark:text-emerald-300">
                (−{imgRes.before ? Math.round((imgRes.saved / imgRes.before) * 100) : 0}%)
              </span>
            </div>
            {imgRes.renamed > 0 && <div className="text-xs text-slate-500 dark:text-slate-400">{imgRes.renamed} ảnh đổi đuôi file, đã cập nhật tham chiếu trong câu hỏi.</div>}
            {imgRes.errors.length > 0 && <div className="mt-1 text-xs text-rose-600 dark:text-rose-300">{imgRes.errors.length} ảnh lỗi: {imgRes.errors.slice(0, 3).join('; ')}</div>}
            {imgRes.samples.length > 0 && (
              <details className="mt-2 text-xs">
                <summary className="cursor-pointer text-slate-500 dark:text-slate-400">Chi tiết {imgRes.samples.length} ảnh đầu</summary>
                <ul className="scroll-thin mt-1 max-h-48 space-y-0.5 overflow-y-auto font-mono">
                  {imgRes.samples.map((s) => (
                    <li key={s.name} className="flex gap-2 text-slate-600 dark:text-slate-300">
                      <span className="flex-1 truncate">{s.name}</span>
                      <span className="tabular-nums">{formatBytes(s.before)} → {formatBytes(s.after)}</span>
                      <span className="w-48 truncate font-sans text-slate-400">{s.note}</span>
                    </li>
                  ))}
                </ul>
              </details>
            )}
          </div>
        )}
      </section>

      {/* ---------------- CSDL */}
      <section className="card p-5">
        <Head icon={Database} title="Chống phân mảnh & tăng tốc CSDL" sub="Kiểm tra toàn vẹn, dựng lại chỉ mục tìm kiếm toàn văn (Smart ID, nội dung, lời giải), REINDEX, ANALYZE, VACUUM." />
        <div className="mb-3 flex flex-wrap gap-1.5 text-xs">
          <span className="badge-muted">{db.indexes} chỉ mục</span>
          <span className={cn('badge', db.fts ? 'bg-emerald-50 text-emerald-700 ring-emerald-600/20 dark:bg-emerald-500/15 dark:text-emerald-300 dark:ring-emerald-400/20' : 'bg-amber-50 text-amber-700 ring-amber-600/20 dark:bg-amber-500/15 dark:text-amber-300 dark:ring-amber-400/20')}>
            Tìm kiếm toàn văn: {db.fts ? 'đang bật' : 'không khả dụng'}
          </span>
          <span className={cn('badge', db.free_ratio > 0.1 ? 'bg-amber-50 text-amber-700 ring-amber-600/20 dark:bg-amber-500/15 dark:text-amber-300 dark:ring-amber-400/20' : 'badge-muted')}>
            Dung lượng trống: {Math.round(db.free_ratio * 100)}%
          </span>
          {db.missing_indexes.length > 0 && (
            <span className="badge bg-amber-50 text-amber-700 ring-amber-600/20 dark:bg-amber-500/15 dark:text-amber-300 dark:ring-amber-400/20">
              Thiếu {db.missing_indexes.length} chỉ mục
            </span>
          )}
        </div>
        <button className="btn-primary" disabled={!!dbJob} onClick={runDb}>
          {dbJob ? <Loader2 className="h-4 w-4 animate-spin" /> : <Wand2 className="h-4 w-4" />} Tối ưu 1-click
        </button>
        <p className="mt-2 text-xs text-slate-500 dark:text-slate-400">Mất vài giây với 10.000 câu. Không sinh file phụ (.wal/.shm) — an toàn với OneDrive.</p>
        {dbJob && <Progress job={dbJob} />}
        {dbRes && (
          <div className="mt-3 rounded-lg border border-slate-200 p-3 text-sm dark:border-ink-line">
            <div className="font-medium text-slate-800 dark:text-slate-100">
              Toàn vẹn: <span className="text-emerald-600 dark:text-emerald-300">{dbRes.integrity}</span> · {formatBytes(dbRes.size_before)} → {formatBytes(dbRes.size_after)} · {dbRes.seconds}s
            </div>
            <div className="text-xs text-slate-500 dark:text-slate-400">
              {dbRes.indexes_created.length ? `Tạo mới ${dbRes.indexes_created.length} chỉ mục. ` : ''}
              {dbRes.search_text_refreshed ? `Cập nhật chỉ mục tìm kiếm của ${fmt(dbRes.search_text_refreshed)} câu.` : 'Chỉ mục tìm kiếm đã đồng bộ.'}
            </div>
          </div>
        )}
      </section>

      {/* ---------------- ảnh rác */}
      <section className="card p-5 lg:col-span-2">
        <Head icon={Trash2} title="Dọn ảnh rác" sub="Đối chiếu thư mục ảnh với CSDL, liệt kê file không câu hỏi nào dùng. Ảnh bị xóa được chuyển vào thùng rác trước, có thể khôi phục." />
        <div className="flex flex-wrap items-center gap-2">
          <button className="btn-outline" onClick={doScan} disabled={busy != null}>
            {busy === 'scan' ? <Loader2 className="h-4 w-4 animate-spin" /> : <ScanSearch className="h-4 w-4" />} Quét ảnh rác
          </button>
          {scan && scan.orphans.length > 0 && (
            <button className="btn-danger border border-rose-200 dark:border-rose-500/30" onClick={trashPicked} disabled={busy != null || !picked.size}>
              {busy === 'trash' ? <Loader2 className="h-4 w-4 animate-spin" /> : <Trash2 className="h-4 w-4" />} Chuyển {fmt(picked.size)} ảnh vào thùng rác
            </button>
          )}
          <span className="ml-auto text-xs text-slate-500 dark:text-slate-400">
            Thùng rác: {fmt(stats.storage.trash_count)} ảnh · {formatBytes(stats.storage.trash_size)}
          </span>
          <button className="btn-ghost text-xs" disabled={!stats.storage.trash_count || busy != null} onClick={() => trashAction('restore')}>
            <RotateCcw className="h-3.5 w-3.5" /> Khôi phục
          </button>
          <button className="btn-danger text-xs" disabled={!stats.storage.trash_count || busy != null} onClick={() => trashAction('empty')}>
            <Trash2 className="h-3.5 w-3.5" /> Dọn sạch
          </button>
        </div>

        {scan && (
          <div className="mt-3 text-sm">
            <p className="text-slate-600 dark:text-slate-300">
              {fmt(scan.referenced)} ảnh đang được dùng ·{' '}
              {scan.orphans.length ? (
                <b className="text-amber-700 dark:text-amber-300">{fmt(scan.orphans.length)} ảnh rác ({formatBytes(scan.total_size)})</b>
              ) : (
                <b className="text-emerald-600 dark:text-emerald-300">không có ảnh rác</b>
              )}
            </p>
            {scan.missing.length > 0 && (
              <p className="mt-1 text-xs text-rose-600 dark:text-rose-300">
                {scan.missing.length} ảnh được câu hỏi tham chiếu nhưng không còn file:{' '}
                {scan.missing.slice(0, 5).map((m) => `${m.name} (${m.smart_ids.slice(0, 2).join(', ')})`).join('; ')}
              </p>
            )}
            {scan.orphans.length > 0 && (
              <div className="mt-2 rounded-lg border border-slate-200 dark:border-ink-line">
                <label className="flex items-center gap-2 border-b border-slate-200 px-3 py-1.5 text-xs text-slate-500 dark:border-ink-line dark:text-slate-400">
                  <input
                    type="checkbox"
                    checked={picked.size === scan.orphans.length}
                    onChange={(e) => setPicked(e.target.checked ? new Set(scan.orphans.map((o) => o.name)) : new Set())}
                  />
                  Chọn tất cả
                </label>
                <ul className="scroll-thin max-h-64 overflow-y-auto">
                  {scan.orphans.slice(0, 500).map((o) => (
                    <li key={o.name} className="flex items-center gap-3 px-3 py-1 text-xs hover:bg-slate-50 dark:hover:bg-white/5">
                      <input type="checkbox" checked={picked.has(o.name)} onChange={() => toggle(o.name)} />
                      <a href={`/images/${o.name}`} target="_blank" rel="noreferrer" className="flex-1 truncate font-mono text-slate-700 hover:underline dark:text-slate-200">
                        {o.name}
                      </a>
                      {o.temp && <span className="badge-muted">tạm</span>}
                      <span className="w-20 text-right tabular-nums text-slate-500 dark:text-slate-400">{formatBytes(o.size)}</span>
                      <span className="w-28 text-right text-slate-400">{new Date(o.mtime * 1000).toLocaleDateString('vi-VN')}</span>
                    </li>
                  ))}
                </ul>
                {scan.orphans.length > 500 && <p className="px-3 py-1.5 text-xs text-slate-400">… và {fmt(scan.orphans.length - 500)} ảnh khác (vẫn được chọn).</p>}
              </div>
            )}
          </div>
        )}
      </section>
    </div>
  );
}
