import { FolderCog, Loader2 } from 'lucide-react';
import { useState } from 'react';
import { systemApi } from '../../api/system';
import { useToast } from '../../context/ToastContext';
import type { SystemInfo } from '../../types';
import Modal from '../common/Modal';
import DataFolderForm from './DataFolderForm';

/** Lần đầu mở bản Desktop (chưa có `data_dir` trong app_config.json): hỏi nơi lưu dữ liệu. */
export default function FirstRunModal({ info, onDone }: { info: SystemInfo; onDone: () => void }) {
  const { notify } = useToast();
  const [custom, setCustom] = useState(false);
  const [busy, setBusy] = useState(false);

  const useDefault = async () => {
    setBusy(true);
    try {
      await systemApi.setDataDir(info.default_data_dir, 'use');
      onDone();
    } catch (e) {
      notify((e as Error).message, 'error');
      setBusy(false);
    }
  };

  return (
    <Modal
      open
      size="lg"
      onClose={useDefault}
      title={
        <span className="inline-flex items-center gap-2">
          <FolderCog className="h-4 w-4" /> Chào mừng đến với ChemBank Studio — chọn nơi lưu dữ liệu
        </span>
      }
    >
      <p className="mb-4 text-sm text-slate-600 dark:text-slate-300">
        Ngân hàng câu hỏi, ảnh và file xuất được lưu trong một thư mục riêng, tách khỏi thư mục cài đặt (cập nhật hay gỡ ứng dụng không
        ảnh hưởng dữ liệu). Có thể đổi lại bất cứ lúc nào trong <b>Cài đặt hệ thống</b>.
      </p>

      <div className="mb-4 rounded-lg border border-slate-200 p-4 dark:border-ink-line">
        <div className="text-sm font-medium text-slate-900 dark:text-white">Thư mục mặc định</div>
        <div className="mt-1 break-all font-mono text-[13px] text-slate-600 dark:text-slate-300">{info.default_data_dir}</div>
        <div className="mt-3 flex flex-wrap gap-2">
          <button className="btn-primary" onClick={useDefault} disabled={busy}>
            {busy && <Loader2 className="h-4 w-4 animate-spin" />}
            Dùng thư mục mặc định
          </button>
          {!custom && (
            <button className="btn-outline" onClick={() => setCustom(true)} disabled={busy}>
              Chọn thư mục khác (VD OneDrive)…
            </button>
          )}
        </div>
      </div>

      {custom && (
        <div className="rounded-lg border border-slate-200 p-4 dark:border-ink-line">
          <DataFolderForm info={info} initialPath="" submitLabel="Dùng thư mục này" onSaved={() => onDone()} />
        </div>
      )}
    </Modal>
  );
}
