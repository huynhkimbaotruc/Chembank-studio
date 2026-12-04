import { DatabaseBackup, Download, FileSpreadsheet, FileText, History, Loader2, ShieldAlert, Upload } from 'lucide-react';
import { useCallback, useEffect, useRef, useState } from 'react';
import { adminApi, downloadDirect, formatBytes } from '../../api/admin';
import { downloadFile } from '../../api/exams';
import { useToast } from '../../context/ToastContext';
import { cn } from '../../lib/utils';
import type { AdminStats, AutoBackup, TreeNode } from '../../types';
import { NodeOptions } from './ArchiveSection';

const fmt = (n: number) => n.toLocaleString('vi-VN');

function Head({ icon: Icon, title, sub }: { icon: typeof FileText; title: string; sub: string }) {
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

export default function ExportSection({ stats, tree }: { stats: AdminStats; tree: TreeNode[] }) {
  const { notify } = useToast();
  const [xlsxIds, setXlsxIds] = useState<Set<number>>(new Set());
  const [bookId, setBookId] = useState<number | null>(null);
  const [withIds, setWithIds] = useState(true);
  const [busy, setBusy] = useState<string | null>(null);
  const [backups, setBackups] = useState<AutoBackup[]>([]);
  const fileRef = useRef<HTMLInputElement>(null);

  const loadBackups = useCallback(() => {
    adminApi.autoBackups().then(setBackups).catch(() => undefined);
  }, []);
  useEffect(loadBackups, [loadBackups]);

  const run = async (key: string, url: string) => {
    setBusy(key);
    try {
      await downloadFile(url);
    } catch (e) {
      notify((e as Error).message, 'error');
    } finally {
      setBusy(null);
    }
  };

  const toggle = (id: number, children: number[] = []) =>
    setXlsxIds((cur) => {
      const n = new Set(cur);
      if (n.has(id)) n.delete(id);
      else {
        n.add(id);
        children.forEach((c) => n.delete(c)); // chọn cả khối => bỏ chọn riêng từng chương
      }
      return n;
    });

  const restore = async (file: File) => {
    if (
      !window.confirm(
        `Khôi phục toàn bộ dữ liệu từ "${file.name}"?\n\nCSDL và thư mục ảnh hiện tại sẽ bị THAY THẾ. Hệ thống tự sao lưu trạng thái hiện tại vào data/backups trước khi khôi phục.`,
      )
    ) {
      if (fileRef.current) fileRef.current.value = '';
      return;
    }
    setBusy('restore');
    try {
      const r = await adminApi.restore(file);
      window.alert(
        `Khôi phục thành công: ${fmt(r.questions)} câu hỏi, ${fmt(r.exams)} đề, ${fmt(r.images)} ảnh.\nBản sao lưu an toàn: ${r.safety_backup}\n\nTrang sẽ tải lại.`,
      );
      localStorage.removeItem('chembank.cart.v1');
      window.location.reload();
    } catch (e) {
      notify((e as Error).message, 'error');
      setBusy(null);
    } finally {
      if (fileRef.current) fileRef.current.value = '';
    }
  };

  const level1 = tree;

  return (
    <div className="grid gap-4 lg:grid-cols-2">
      {/* ---------------- Excel */}
      <section className="card p-5">
        <Head
          icon={FileSpreadsheet}
          title="Xuất Excel (.xlsx)"
          sub="Mỗi Chương một sheet + sheet Tổng quan. Cột: Smart ID, Khối, Chương, Bài, Dạng, LT/BT, Dạng thức, Mức độ, Nội dung, Phương án, Đáp án, Lời giải, Số lần dùng."
        />
        <div className="scroll-thin max-h-60 space-y-2 overflow-y-auto rounded-lg border border-slate-200 p-3 dark:border-ink-line">
          {level1.map((g) => {
            const chapters = g.children.filter((c) => !c.kind);
            const all = xlsxIds.has(g.id);
            return (
              <div key={g.id}>
                <label className="flex items-center gap-2 text-sm font-medium text-slate-800 dark:text-slate-100">
                  <input type="checkbox" checked={all} onChange={() => toggle(g.id, chapters.map((c) => c.id))} />
                  {g.name} <span className="text-xs font-normal text-slate-400">({fmt(g.question_count)})</span>
                </label>
                <div className="ml-6 mt-1 flex flex-wrap gap-1.5">
                  {chapters.map((c) => (
                    <button
                      key={c.id}
                      disabled={all}
                      className={cn('chip', (all || xlsxIds.has(c.id)) && 'chip-active', all && 'cursor-default')}
                      onClick={() => toggle(c.id)}
                      title={`${c.name} — ${fmt(c.question_count)} câu`}
                    >
                      {c.code}
                    </button>
                  ))}
                </div>
              </div>
            );
          })}
        </div>
        <div className="mt-3 flex items-center gap-2">
          <button className="btn-primary" disabled={busy != null} onClick={() => run('xlsx', adminApi.xlsxUrl([...xlsxIds]))}>
            {busy === 'xlsx' ? <Loader2 className="h-4 w-4 animate-spin" /> : <Download className="h-4 w-4" />}
            {xlsxIds.size ? `Xuất ${xlsxIds.size} nhánh đã chọn` : `Xuất toàn bộ (${fmt(stats.totals.questions)} câu)`}
          </button>
          {xlsxIds.size > 0 && (
            <button className="btn-ghost text-xs" onClick={() => setXlsxIds(new Set())}>
              Bỏ chọn
            </button>
          )}
        </div>
      </section>

      {/* ---------------- Word chuyên đề */}
      <section className="card p-5">
        <Head
          icon={FileText}
          title="Tài liệu chuyên đề Word (.docx)"
          sub="Trang bìa → A. Câu hỏi lý thuyết → B. Các dạng bài tập → Bảng đáp án & hướng dẫn giải chi tiết. Công thức là Equation gốc của Word."
        />
        <label className="label" htmlFor="book-node">Chương / Chuyên đề</label>
        <select id="book-node" className="input" value={bookId ?? ''} onChange={(e) => setBookId(e.target.value ? Number(e.target.value) : null)}>
          <option value="">— Chọn Chương hoặc Chuyên đề HSG —</option>
          <NodeOptions tree={tree} />
        </select>
        <label className="mt-3 flex items-center gap-2 text-sm">
          <input type="checkbox" checked={withIds} onChange={(e) => setWithIds(e.target.checked)} />
          Ghi Smart ID & mức độ dưới mỗi câu (bản cho giáo viên)
        </label>
        <button className="btn-primary mt-3" disabled={bookId == null || busy != null} onClick={() => bookId != null && run('book', adminApi.bookUrl(bookId, withIds))}>
          {busy === 'book' ? <Loader2 className="h-4 w-4 animate-spin" /> : <Download className="h-4 w-4" />} Tạo tài liệu Word
        </button>
        {busy === 'book' && <p className="mt-2 text-xs text-slate-500 dark:text-slate-400">Đang dựng tài liệu… chương nhiều câu có ảnh có thể mất 10–20 giây.</p>}
      </section>

      {/* ---------------- sao lưu */}
      <section className="card p-5 lg:col-span-2">
        <Head
          icon={DatabaseBackup}
          title="Sao lưu & khôi phục toàn hệ thống"
          sub="Gói ChemBank_Backup_YYYY-MM-DD.zip gồm chembank.db + toàn bộ thư mục ảnh. Bản chụp nhất quán kể cả khi đang dùng."
        />
        <div className="flex flex-wrap items-center gap-2">
          <button className="btn-primary" onClick={() => downloadDirect(adminApi.backupUrl)}>
            <Download className="h-4 w-4" /> Tải bản sao lưu
          </button>
          <span className="text-xs text-slate-500 dark:text-slate-400">
            ≈ {formatBytes(stats.storage.db_size + stats.storage.images_size)} (CSDL + {fmt(stats.storage.images_count)} ảnh)
          </span>
          <button className="btn-outline ml-auto" disabled={busy != null} onClick={() => fileRef.current?.click()}>
            {busy === 'restore' ? <Loader2 className="h-4 w-4 animate-spin" /> : <Upload className="h-4 w-4" />} Khôi phục từ file…
          </button>
          <input ref={fileRef} type="file" accept=".zip" className="hidden" onChange={(e) => e.target.files?.[0] && restore(e.target.files[0])} />
        </div>
        <div className="mt-3 flex gap-2 rounded-lg border border-amber-200 bg-amber-50/70 p-3 text-xs text-amber-900 dark:border-amber-500/30 dark:bg-amber-500/10 dark:text-amber-200">
          <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0" />
          <span>
            Khôi phục sẽ <b>thay thế toàn bộ</b> câu hỏi, đề thi, cài đặt và ảnh hiện tại. Trước khi thay, hệ thống tự lưu một bản{' '}
            <code className="font-mono">Truoc_khoi_phuc_*.zip</code> (giữ 3 bản gần nhất) để quay lại nếu chọn nhầm file. Nên lưu bản sao lưu ra ổ
            khác hoặc USB, không chỉ trong OneDrive.
          </span>
        </div>
        {backups.length > 0 && (
          <div className="mt-3">
            <div className="mb-1 flex items-center gap-1.5 text-xs font-medium text-slate-500 dark:text-slate-400">
              <History className="h-3.5 w-3.5" /> Bản sao lưu tự động trước khi khôi phục
            </div>
            <ul className="space-y-1">
              {backups.map((b) => (
                <li key={b.name} className="flex items-center gap-3 text-xs">
                  <span className="flex-1 truncate font-mono text-slate-700 dark:text-slate-200">{b.name}</span>
                  <span className="text-slate-500 dark:text-slate-400">{formatBytes(b.size)}</span>
                  <button className="icon-btn" title="Tải về" onClick={() => downloadDirect(adminApi.autoBackupUrl(b.name))}>
                    <Download className="h-3.5 w-3.5" />
                  </button>
                </li>
              ))}
            </ul>
          </div>
        )}
      </section>
    </div>
  );
}
