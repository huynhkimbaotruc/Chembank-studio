import { Archive, Download, Loader2, PackageOpen, Trash2, Upload } from 'lucide-react';
import { useCallback, useEffect, useRef, useState } from 'react';
import { adminApi, downloadDirect, formatBytes } from '../../api/admin';
import { useToast } from '../../context/ToastContext';
import { cn } from '../../lib/utils';
import type { AdminStats, ArchiveImportResult, ArchiveInfo, ArchivePreview, TreeNode } from '../../types';

const fmt = (n: number) => n.toLocaleString('vi-VN');

export function NodeOptions({ tree }: { tree: TreeNode[] }) {
  return (
    <>
      {tree.map((g) => (
        <optgroup key={g.id} label={g.name}>
          <option value={g.id}>
            {g.code} · Cả {g.name} ({fmt(g.question_count)} câu)
          </option>
          {g.children
            .filter((c) => !c.kind)
            .map((c) => (
              <option key={c.id} value={c.id}>
                {'  '}
                {c.path_code} · {c.name} ({fmt(c.question_count)})
              </option>
            ))}
        </optgroup>
      ))}
    </>
  );
}

export default function ArchiveSection({ stats, tree, onChanged }: { stats: AdminStats; tree: TreeNode[]; onChanged: () => void }) {
  const { notify } = useToast();
  const [mode, setMode] = useState<'node' | 'year'>('year');
  const [nodeId, setNodeId] = useState<number | null>(null);
  const [year, setYear] = useState<string>(stats.school_years[stats.school_years.length - 1]?.year ?? '');
  const [remove, setRemove] = useState(false);
  const [keepUsed, setKeepUsed] = useState(true);
  const [preview, setPreview] = useState<ArchivePreview | null>(null);
  const [archives, setArchives] = useState<ArchiveInfo[]>([]);
  const [busy, setBusy] = useState<string | null>(null);
  const [lastImport, setLastImport] = useState<ArchiveImportResult | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);

  const sel = { node: mode === 'node' ? nodeId : null, year: mode === 'year' ? year || null : null };

  const loadList = useCallback(() => {
    adminApi.archives().then(setArchives).catch((e) => notify((e as Error).message, 'error'));
  }, [notify]);
  useEffect(loadList, [loadList]);

  useEffect(() => {
    setPreview(null);
    if (sel.node == null && !sel.year) return;
    let alive = true;
    adminApi
      .archivePreview(sel.node, sel.year)
      .then((p) => alive && setPreview(p))
      .catch(() => undefined);
    return () => {
      alive = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sel.node, sel.year, stats]);

  const create = async () => {
    if (!preview?.count) return;
    const removing = remove ? preview.count - (keepUsed ? preview.used : 0) : 0;
    if (remove && !window.confirm(`Đóng gói ${fmt(preview.count)} câu "${preview.label}" rồi XÓA ${fmt(removing)} câu khỏi CSDL chính?\nGói được kiểm tra trước khi xóa và có thể nạp lại bất cứ lúc nào.`)) return;
    setBusy('create');
    try {
      const r = await adminApi.createArchive({ node_id: sel.node, school_year: sel.year, remove, keep_used: keepUsed });
      notify(
        `Đã đóng gói ${fmt(r.archived)} câu + ${fmt(r.images)} ảnh.` +
          (remove ? ` Đã gỡ ${fmt(r.removed)} câu khỏi CSDL${r.kept_used ? `, giữ ${fmt(r.kept_used)} câu đã dùng trong đề` : ''}.` : ''),
      );
      loadList();
      onChanged();
    } catch (e) {
      notify((e as Error).message, 'error');
    } finally {
      setBusy(null);
    }
  };

  const reload = async (name: string | File) => {
    setBusy(typeof name === 'string' ? name : 'upload');
    try {
      const r = typeof name === 'string' ? await adminApi.restoreArchive(name) : await adminApi.importArchive(name);
      setLastImport(r);
      notify(`Đã nạp lại ${fmt(r.created)} câu${r.skipped_existing ? `, bỏ qua ${fmt(r.skipped_existing)} câu đã có` : ''}.`);
      onChanged();
    } catch (e) {
      notify((e as Error).message, 'error');
    } finally {
      setBusy(null);
      if (fileRef.current) fileRef.current.value = '';
    }
  };

  const del = async (a: ArchiveInfo) => {
    if (!window.confirm(`Xóa vĩnh viễn gói "${a.name}"?\nCâu hỏi chỉ còn trong gói này sẽ mất hẳn nếu chưa nạp lại hoặc chưa tải gói về máy.`)) return;
    try {
      await adminApi.deleteArchive(a.name);
      loadList();
      onChanged();
    } catch (e) {
      notify((e as Error).message, 'error');
    }
  };

  return (
    <div className="grid gap-4 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.2fr)]">
      <section className="card p-5">
        <div className="mb-3 flex items-center gap-2">
          <Archive className="h-4 w-4 text-brand-600 dark:text-brand-300" />
          <h3 className="text-sm font-semibold text-slate-900 dark:text-white">Đóng gói & tách dữ liệu</h3>
        </div>
        <p className="mb-4 text-xs text-slate-500 dark:text-slate-400">
          Xuất một Khối/Chương hoặc các câu tạo trong một năm học cũ thành gói <code className="font-mono">.zip</code> độc lập (câu hỏi + ảnh + vị
          trí trên cây). Có thể gỡ khỏi CSDL chính cho nhẹ máy và nạp lại bất cứ lúc nào.
        </p>
        <div className="mb-3 flex gap-1.5">
          <button className={cn('chip', mode === 'year' && 'chip-active')} onClick={() => setMode('year')}>
            Theo năm học
          </button>
          <button className={cn('chip', mode === 'node' && 'chip-active')} onClick={() => setMode('node')}>
            Theo Khối / Chương
          </button>
        </div>
        {mode === 'year' ? (
          <select className="input" value={year} onChange={(e) => setYear(e.target.value)} aria-label="Năm học">
            {stats.school_years.length === 0 && <option value="">(chưa có dữ liệu)</option>}
            {stats.school_years.map((y) => (
              <option key={y.year} value={y.year}>
                Năm học {y.year} — {fmt(y.count)} câu
              </option>
            ))}
          </select>
        ) : (
          <select className="input" value={nodeId ?? ''} onChange={(e) => setNodeId(e.target.value ? Number(e.target.value) : null)} aria-label="Nhánh">
            <option value="">— Chọn Khối / Chương —</option>
            <NodeOptions tree={tree} />
          </select>
        )}

        <div className="mt-3 space-y-2 text-sm">
          <label className="flex items-start gap-2">
            <input type="checkbox" className="mt-1" checked={remove} onChange={(e) => setRemove(e.target.checked)} />
            <span>
              Gỡ khỏi CSDL chính sau khi đóng gói
              <span className="block text-xs text-slate-500 dark:text-slate-400">Ảnh không còn câu nào dùng cũng được xóa (đã nằm trong gói).</span>
            </span>
          </label>
          <label className={cn('flex items-start gap-2', !remove && 'opacity-50')}>
            <input type="checkbox" className="mt-1" disabled={!remove} checked={keepUsed} onChange={(e) => setKeepUsed(e.target.checked)} />
            <span>
              Giữ lại câu đã dùng trong đề đã lưu
              <span className="block text-xs text-slate-500 dark:text-slate-400">Để đề cũ vẫn xuất Word / trộn lại được.</span>
            </span>
          </label>
        </div>

        <div className="mt-4 flex items-center gap-3">
          <button className="btn-primary" disabled={!preview?.count || busy != null} onClick={create}>
            {busy === 'create' ? <Loader2 className="h-4 w-4 animate-spin" /> : <Archive className="h-4 w-4" />}
            {remove ? 'Đóng gói & gỡ' : 'Đóng gói'}
          </button>
          {preview && (
            <span className="text-xs text-slate-500 dark:text-slate-400">
              {fmt(preview.count)} câu · {fmt(preview.used)} câu đã dùng trong đề
              {remove && ` · sẽ gỡ ${fmt(preview.count - (keepUsed ? preview.used : 0))} câu`}
            </span>
          )}
        </div>
      </section>

      <section className="card p-5">
        <div className="mb-3 flex items-center gap-2">
          <PackageOpen className="h-4 w-4 text-brand-600 dark:text-brand-300" />
          <h3 className="text-sm font-semibold text-slate-900 dark:text-white">Các gói lưu trữ</h3>
          <span className="text-xs text-slate-400">data/archives</span>
          <button className="btn-outline ml-auto text-xs" disabled={busy != null} onClick={() => fileRef.current?.click()}>
            {busy === 'upload' ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Upload className="h-3.5 w-3.5" />} Nạp gói từ máy…
          </button>
          <input
            ref={fileRef}
            type="file"
            accept=".zip"
            className="hidden"
            onChange={(e) => e.target.files?.[0] && reload(e.target.files[0])}
          />
        </div>
        {archives.length === 0 ? (
          <p className="rounded-lg border border-dashed border-slate-200 py-8 text-center text-xs text-slate-400 dark:border-ink-line">Chưa có gói lưu trữ nào.</p>
        ) : (
          <ul className="divide-y divide-slate-100 dark:divide-ink-line/60">
            {archives.map((a) => (
              <li key={a.name} className="flex items-center gap-3 py-2">
                <div className="min-w-0 flex-1">
                  <div className="truncate text-sm font-medium text-slate-800 dark:text-slate-100">{a.label || a.name}</div>
                  <div className="truncate text-xs text-slate-500 dark:text-slate-400">
                    {fmt(a.questions)} câu · {fmt(a.images)} ảnh · {formatBytes(a.size)}
                    {a.created_at && ` · ${new Date(a.created_at).toLocaleString('vi-VN')}`}
                    {!a.valid && <span className="ml-1 text-rose-500">(không đọc được)</span>}
                  </div>
                </div>
                <button className="btn-outline text-xs" disabled={busy != null || !a.valid} onClick={() => reload(a.name)} title="Nạp lại vào CSDL (bỏ qua câu đã có)">
                  {busy === a.name ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <PackageOpen className="h-3.5 w-3.5" />} Nạp lại
                </button>
                <button className="icon-btn" onClick={() => downloadDirect(adminApi.archiveUrl(a.name))} title="Tải gói về máy">
                  <Download className="h-3.5 w-3.5" />
                </button>
                <button className="icon-btn hover:!text-rose-600" onClick={() => del(a)} title="Xóa gói">
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </li>
            ))}
          </ul>
        )}
        {lastImport && (
          <p className="mt-3 rounded-lg bg-emerald-50 px-3 py-2 text-xs text-emerald-800 dark:bg-emerald-500/10 dark:text-emerald-200">
            Lần nạp gần nhất{lastImport.label ? ` (${lastImport.label})` : ''}: thêm {fmt(lastImport.created)} câu, bỏ qua {fmt(lastImport.skipped_existing)} câu đã có
            {lastImport.nodes_created ? `, tạo ${lastImport.nodes_created} nhánh mới` : ''}, chép {fmt(lastImport.images_copied)} ảnh.
          </p>
        )}
      </section>
    </div>
  );
}
