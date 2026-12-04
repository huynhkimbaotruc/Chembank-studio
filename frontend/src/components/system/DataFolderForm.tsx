import { AlertTriangle, CheckCircle2, Database, FolderOpen, FolderSearch, Loader2 } from 'lucide-react';
import { useEffect, useState } from 'react';
import { formatBytes } from '../../api/admin';
import { restartAndWait, systemApi } from '../../api/system';
import { useToast } from '../../context/ToastContext';
import { desktop } from '../../lib/desktop';
import { cn } from '../../lib/utils';
import type { DataDirMode, FolderInfo, SystemInfo } from '../../types';

interface Props {
  info: SystemInfo;
  /** Đường dẫn điền sẵn (mặc định: thư mục đang dùng) */
  initialPath?: string;
  /** Gọi khi đã lưu cấu hình mà không cần/không thể khởi động lại tự động */
  onSaved?: (message: string) => void;
  submitLabel?: string;
}

const MODES: { key: DataDirMode; title: string; desc: string }[] = [
  { key: 'copy', title: 'Chuyển dữ liệu hiện tại sang', desc: 'Chép CSDL + ảnh đang dùng sang thư mục mới (thư mục cũ giữ nguyên làm bản dự phòng).' },
  { key: 'fresh', title: 'Bắt đầu ngân hàng mới', desc: 'Thư mục mới chỉ có khung chương trình + câu hỏi mẫu.' },
];

export default function DataFolderForm({ info, initialPath, onSaved, submitLabel = 'Áp dụng thư mục này' }: Props) {
  const { notify } = useToast();
  const [path, setPath] = useState(initialPath ?? info.data_dir);
  const [folder, setFolder] = useState<FolderInfo | null>(null);
  const [checking, setChecking] = useState(false);
  const [picking, setPicking] = useState(false);
  const [mode, setMode] = useState<DataDirMode>('copy');
  const [phase, setPhase] = useState<'idle' | 'saving' | 'restarting'>('idle');

  // kiểm tra thư mục (debounce) mỗi khi đường dẫn đổi
  useEffect(() => {
    const p = path.trim();
    if (!p) {
      setFolder(null);
      return;
    }
    setChecking(true);
    const t = window.setTimeout(() => {
      systemApi
        .inspect(p)
        .then(setFolder)
        .catch((e) => setFolder({ path: p, exists: false, has_data: false, questions: null, db_size: 0, is_current: false, problem: (e as Error).message }))
        .finally(() => setChecking(false));
    }, 350);
    return () => window.clearTimeout(t);
  }, [path]);

  const pick = async () => {
    setPicking(true);
    try {
      const initial = path.trim() || info.data_dir;
      // Trong app Desktop: hộp thoại gốc của Electron (gắn với cửa sổ); trình duyệt: máy chủ mở hộp thoại HĐH
      const picked = desktop ? await desktop.pickFolder(initial) : (await systemApi.pickFolder(initial)).path;
      if (picked) setPath(picked);
    } catch (e) {
      notify((e as Error).message, 'error');
    } finally {
      setPicking(false);
    }
  };

  const effectiveMode: DataDirMode = folder?.has_data || folder?.is_current ? 'use' : mode;

  const apply = async () => {
    if (!folder || folder.problem) return;
    if (effectiveMode === 'use' && folder.has_data && !folder.is_current) {
      const ok = window.confirm(
        `Thư mục này đã có ngân hàng câu hỏi (${folder.questions ?? '?'} câu). ChemBank sẽ chuyển sang dùng dữ liệu đó.\n` +
          'Dữ liệu ở thư mục hiện tại vẫn được giữ nguyên. Tiếp tục?',
      );
      if (!ok) return;
    }
    setPhase('saving');
    try {
      const r = await systemApi.setDataDir(folder.path, effectiveMode);
      const copied = r.copied ? ` Đã chép ${r.copied.files} file ảnh/tệp kèm theo.` : '';
      if (r.env_override) {
        onSaved?.(`Đã lưu cấu hình.${copied} Lưu ý: biến môi trường CHEMBANK_DATA_DIR đang được đặt nên vẫn ưu tiên thư mục cũ.`);
      } else if (!r.restart_required) {
        onSaved?.('Đã lưu: tiếp tục dùng thư mục hiện tại.');
      } else if (r.can_restart) {
        setPhase('restarting');
        await restartAndWait();
        window.localStorage.removeItem('chembank.cart.v1'); // giỏ đề thuộc ngân hàng cũ
        window.location.reload();
        return;
      } else {
        onSaved?.(`Đã lưu thư mục dữ liệu mới.${copied} Hãy đóng cửa sổ máy chủ (start_windows.bat / start_mac.command) rồi mở lại để áp dụng.`);
      }
    } catch (e) {
      notify((e as Error).message, 'error');
    }
    setPhase('idle');
  };

  const busy = phase !== 'idle';

  return (
    <div className="space-y-4">
      <div>
        <div className="label">Thư mục lưu trữ dữ liệu (Data Folder)</div>
        <div className="flex gap-2">
          <input
            className="input flex-1 font-mono text-[13px]"
            value={path}
            onChange={(e) => setPath(e.target.value)}
            placeholder="VD: C:\Users\Ten\OneDrive\ChemBank_Data"
            spellCheck={false}
            disabled={busy}
          />
          <button className="btn-outline shrink-0" onClick={pick} disabled={busy || picking} title="Mở hộp thoại chọn thư mục">
            {picking ? <Loader2 className="h-4 w-4 animate-spin" /> : <FolderOpen className="h-4 w-4" />}
            Chọn thư mục…
          </button>
        </div>
        <p className="mt-1.5 text-xs text-slate-500 dark:text-slate-400">
          Có thể chọn thư mục trong OneDrive/Google Drive để dùng chung giữa nhiều máy (không mở ứng dụng trên 2 máy cùng lúc).
        </p>
      </div>

      <div className="min-h-[52px] rounded-lg border border-slate-200 bg-slate-50/70 px-3.5 py-2.5 text-sm dark:border-ink-line dark:bg-white/[0.03]">
        {checking || !folder ? (
          <span className="inline-flex items-center gap-2 text-slate-500 dark:text-slate-400">
            {checking ? <Loader2 className="h-4 w-4 animate-spin" /> : <FolderSearch className="h-4 w-4" />}
            {checking ? 'Đang kiểm tra thư mục…' : 'Nhập hoặc chọn một thư mục.'}
          </span>
        ) : folder.problem ? (
          <span className="inline-flex items-start gap-2 text-red-600 dark:text-red-400">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
            {folder.problem}
          </span>
        ) : folder.is_current ? (
          <span className="inline-flex items-center gap-2 text-emerald-700 dark:text-emerald-400">
            <CheckCircle2 className="h-4 w-4" /> Đây là thư mục đang dùng
            {folder.questions != null && ` — ${folder.questions} câu hỏi, ${formatBytes(folder.db_size)}`}.
          </span>
        ) : folder.has_data ? (
          <span className="inline-flex items-center gap-2 text-brand-700 dark:text-brand-300">
            <Database className="h-4 w-4" /> Thư mục đã có ngân hàng câu hỏi:{' '}
            {folder.questions != null ? `${folder.questions} câu` : 'không đọc được số câu'}, {formatBytes(folder.db_size)}. Sẽ dùng
            dữ liệu có sẵn này.
          </span>
        ) : (
          <span className="inline-flex items-center gap-2 text-slate-600 dark:text-slate-300">
            <FolderOpen className="h-4 w-4" />
            {folder.exists ? 'Thư mục trống (chưa có dữ liệu ChemBank).' : 'Thư mục chưa tồn tại — sẽ được tạo mới.'}
          </span>
        )}
      </div>

      {folder && !folder.problem && !folder.has_data && !folder.is_current && (
        <div className="grid gap-2 sm:grid-cols-2">
          {MODES.map((m) => (
            <button
              key={m.key}
              type="button"
              onClick={() => setMode(m.key)}
              disabled={busy}
              className={cn(
                'rounded-lg border px-3.5 py-2.5 text-left transition',
                mode === m.key
                  ? 'border-brand-500 bg-brand-50 ring-1 ring-brand-500 dark:border-brand-400 dark:bg-brand-500/10 dark:ring-brand-400'
                  : 'border-slate-200 hover:border-slate-300 dark:border-ink-line dark:hover:border-slate-500',
              )}
            >
              <div className="text-sm font-medium text-slate-900 dark:text-white">{m.title}</div>
              <div className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">{m.desc}</div>
            </button>
          ))}
        </div>
      )}

      <div className="flex items-center justify-end gap-3">
        {phase === 'restarting' && (
          <span className="inline-flex items-center gap-2 text-sm text-slate-500 dark:text-slate-400">
            <Loader2 className="h-4 w-4 animate-spin" /> Đang khởi động lại với thư mục mới…
          </span>
        )}
        <button className="btn-primary" onClick={apply} disabled={busy || checking || !folder || !!folder.problem}>
          {phase === 'saving' && <Loader2 className="h-4 w-4 animate-spin" />}
          {submitLabel}
        </button>
      </div>
    </div>
  );
}
