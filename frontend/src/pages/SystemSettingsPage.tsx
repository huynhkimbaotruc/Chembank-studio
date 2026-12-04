import { AlertTriangle, FolderOpen, HardDrive, Info, Loader2, RotateCw, Settings2 } from 'lucide-react';
import { useCallback, useEffect, useState, type ReactNode } from 'react';
import { formatBytes } from '../api/admin';
import { restartAndWait, systemApi } from '../api/system';
import DataFolderForm from '../components/system/DataFolderForm';
import { desktop } from '../lib/desktop';
import { useToast } from '../context/ToastContext';
import type { SystemInfo } from '../types';

const SOURCE_LABEL: Record<SystemInfo['data_dir_source'], string> = {
  env: 'biến môi trường CHEMBANK_DATA_DIR',
  config: 'app_config.json',
  default: 'mặc định',
};

export default function SystemSettingsPage() {
  const { notify } = useToast();
  const [info, setInfo] = useState<SystemInfo | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [restarting, setRestarting] = useState(false);

  const load = useCallback(() => {
    systemApi.info().then(setInfo).catch((e) => notify((e as Error).message, 'error'));
  }, [notify]);
  useEffect(load, [load]);

  if (!info) {
    return (
      <div className="flex h-full items-center justify-center">
        <Loader2 className="h-5 w-5 animate-spin text-slate-400" />
      </div>
    );
  }

  const restart = async () => {
    setRestarting(true);
    try {
      await restartAndWait();
      window.location.reload();
    } catch (e) {
      notify((e as Error).message, 'error');
      setRestarting(false);
    }
  };

  const pending = info.restart_pending;
  const row = (k: string, v: ReactNode) => (
    <div className="grid grid-cols-[180px_1fr] gap-3 py-1.5 text-sm">
      <div className="text-slate-500 dark:text-slate-400">{k}</div>
      <div className="min-w-0 break-all text-slate-800 dark:text-slate-100">{v}</div>
    </div>
  );

  return (
    <div className="scroll-thin h-full overflow-y-auto">
      <div className="mx-auto max-w-3xl px-6 py-8">
        <div className="mb-6 flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-50 text-brand-700 dark:bg-brand-500/15 dark:text-brand-300">
            <Settings2 className="h-5 w-5" />
          </div>
          <div>
            <h1 className="text-xl font-semibold tracking-tight text-slate-900 dark:text-white">Cài đặt hệ thống</h1>
            <p className="text-sm text-slate-500 dark:text-slate-400">Nơi lưu CSDL, ảnh và file xuất của ChemBank Studio trên máy này.</p>
          </div>
        </div>

        {info.data_dir_warning && (
          <div className="mb-5 flex gap-2.5 rounded-lg border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-900 dark:border-amber-500/40 dark:bg-amber-500/10 dark:text-amber-200">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
            <div>{info.data_dir_warning}</div>
          </div>
        )}
        {message && (
          <div className="mb-5 flex gap-2.5 rounded-lg border border-brand-200 bg-brand-50 px-4 py-3 text-sm text-brand-900 dark:border-brand-500/40 dark:bg-brand-500/10 dark:text-brand-100">
            <Info className="mt-0.5 h-4 w-4 shrink-0" />
            <div>{message}</div>
          </div>
        )}

        <section className="card mb-5 p-5">
          <div className="mb-2 flex items-center gap-2 text-[15px] font-semibold text-slate-900 dark:text-white">
            <HardDrive className="h-4 w-4" /> Thư mục dữ liệu đang dùng
          </div>
          {row('Đường dẫn', <span className="font-mono text-[13px]">{info.data_dir}</span>)}
          {row('Nguồn thiết lập', SOURCE_LABEL[info.data_dir_source])}
          {row('Dung lượng CSDL', formatBytes(info.db_size))}
          {desktop &&
            row(
              'Mở nhanh',
              <button className="btn-ghost -ml-2 !py-0.5 text-sm" onClick={() => desktop?.openPath(info.data_dir)}>
                <FolderOpen className="h-4 w-4" /> Mở thư mục dữ liệu
              </button>,
            )}
          {pending && row('Đã chọn (chờ khởi động lại)', <span className="font-mono text-[13px]">{info.configured_data_dir}</span>)}
          {row('File cấu hình', <span className="font-mono text-[13px]">{info.config_path}</span>)}
          {row(
            'Chế độ chạy',
            <>
              {info.mode === 'desktop' ? 'Desktop' : 'Mã nguồn (script khởi động)'}
              {info.frozen && ' — bản đóng gói'}
              {info.port && ` · cổng ${info.port}`} · phiên bản {info.version}
            </>,
          )}
          {info.can_restart && (
            <div className="mt-3 flex justify-end">
              <button className="btn-outline" onClick={restart} disabled={restarting}>
                {restarting ? <Loader2 className="h-4 w-4 animate-spin" /> : <RotateCw className="h-4 w-4" />}
                Khởi động lại máy chủ
              </button>
            </div>
          )}
        </section>

        <section className="card p-5">
          <div className="mb-1 text-[15px] font-semibold text-slate-900 dark:text-white">Đổi thư mục dữ liệu</div>
          <p className="mb-4 text-sm text-slate-500 dark:text-slate-400">
            Không bao giờ ghi đè dữ liệu sẵn có. Sau khi đổi, ứng dụng {info.can_restart ? 'tự khởi động lại' : 'cần được mở lại'} để dùng thư mục mới.
          </p>
          {info.env_override && (
            <p className="mb-4 rounded-lg bg-slate-100 px-3 py-2 text-xs text-slate-600 dark:bg-white/5 dark:text-slate-300">
              Biến môi trường CHEMBANK_DATA_DIR đang được đặt nên luôn được ưu tiên hơn thiết lập ở đây.
            </p>
          )}
          <DataFolderForm
            info={info}
            onSaved={(m) => {
              setMessage(m);
              load();
            }}
          />
        </section>
      </div>
    </div>
  );
}
