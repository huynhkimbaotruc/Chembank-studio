// Cách 2 — Nhập nhanh theo danh sách Smart ID: kiểm tra hợp lệ trước, rồi nạp đúng các câu đó vào giỏ.
import { AlertTriangle, CheckCircle2, ListChecks, Loader2, ListPlus } from 'lucide-react';
import { useEffect, useState } from 'react';
import { questionsApi } from '../../api/questions';
import { useCart } from '../../context/CartContext';
import { useToast } from '../../context/ToastContext';
import { cn } from '../../lib/utils';
import type { ResolveIdsResult } from '../../types';
import { LevelBadge, QTypeBadge } from '../common/Badges';
import MathText from '../common/MathText';
import Modal from '../common/Modal';

interface Props {
  open: boolean;
  onClose: () => void;
}

export default function IdImportModal({ open, onClose }: Props) {
  const cart = useCart();
  const { notify } = useToast();
  const [text, setText] = useState('');
  const [result, setResult] = useState<ResolveIdsResult | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (open) setResult(null);
  }, [open]);

  const check = async () => {
    if (!text.trim()) return;
    setBusy(true);
    try {
      setResult(await questionsApi.resolveIds(text));
    } catch (e) {
      notify((e as Error).message, 'error');
    } finally {
      setBusy(false);
    }
  };

  const fresh = result ? result.found.filter((q) => !cart.has(q.id)) : [];

  const apply = () => {
    if (!result) return;
    const added = cart.addMany(result.found);
    notify(
      `Đã nạp ${added} câu vào giỏ đề` + (result.found.length - added ? ` (${result.found.length - added} câu đã có sẵn)` : ''),
    );
    setText('');
    setResult(null);
    onClose();
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      size="lg"
      title={
        <span className="inline-flex items-center gap-2">
          <ListChecks className="h-4 w-4 text-brand-600 dark:text-brand-300" /> Nhập nhanh theo Smart ID
        </span>
      }
      footer={
        <>
          <button className="btn-ghost" onClick={onClose}>
            Đóng
          </button>
          {result ? (
            <button className="btn-primary" onClick={apply} disabled={!fresh.length}>
              <ListPlus className="h-4 w-4" /> Nạp {fresh.length} câu vào giỏ
            </button>
          ) : (
            <button className="btn-primary" onClick={check} disabled={busy || !text.trim()}>
              {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <CheckCircle2 className="h-4 w-4" />} Kiểm tra
            </button>
          )}
        </>
      }
    >
      <label className="label">Dán danh sách mã câu hỏi</label>
      <textarea
        autoFocus
        className="input min-h-[110px] font-mono text-xs"
        placeholder={'H11-C02-B01-D01-LT-0001, H11-C02-B01-D02-BT-0005\nHSG-PC-D01-LT-0001'}
        value={text}
        onChange={(e) => {
          setText(e.target.value);
          setResult(null);
        }}
        onKeyDown={(e) => {
          if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) check();
        }}
      />
      <p className="mt-1 text-[11px] text-slate-400">
        Phân cách bằng dấu phẩy, chấm phẩy, khoảng trắng hoặc xuống dòng · Ctrl+Enter để kiểm tra
      </p>

      {result && (
        <div className="mt-4 space-y-3">
          <div className="flex flex-wrap gap-2 text-xs">
            <span className="badge bg-emerald-50 text-emerald-700 dark:bg-emerald-500/10 dark:text-emerald-300">
              Hợp lệ: {result.found.length}
            </span>
            {result.found.length - fresh.length > 0 && (
              <span className="badge-muted">Đã có trong giỏ: {result.found.length - fresh.length}</span>
            )}
            {result.missing.length > 0 && (
              <span className="badge bg-rose-50 text-rose-700 dark:bg-rose-500/10 dark:text-rose-300">
                Không tìm thấy: {result.missing.length}
              </span>
            )}
          </div>

          {result.missing.length > 0 && (
            <div className="rounded-lg bg-rose-50 p-3 text-xs text-rose-800 dark:bg-rose-500/10 dark:text-rose-200">
              <div className="mb-1 flex items-center gap-1.5 font-medium">
                <AlertTriangle className="h-3.5 w-3.5" /> Các mã không có trong ngân hàng (sẽ bị bỏ qua):
              </div>
              <div className="break-all font-mono">{result.missing.join(', ')}</div>
            </div>
          )}

          <ol className="space-y-1.5">
            {result.found.map((q, i) => {
              const inCart = cart.has(q.id);
              return (
                <li
                  key={q.id}
                  className={cn(
                    'flex items-start gap-2 rounded-lg border border-slate-200/80 p-2 text-sm dark:border-ink-line/70',
                    inCart && 'opacity-60',
                  )}
                >
                  <span className="mt-0.5 w-5 shrink-0 text-right text-xs font-semibold text-slate-400">{i + 1}.</span>
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span className="smart-id">{q.smart_id}</span>
                      <LevelBadge level={q.level} />
                      <QTypeBadge qtype={q.qtype} />
                      {inCart && <span className="badge-muted">đã trong giỏ</span>}
                    </div>
                    <div className="mt-0.5 line-clamp-2 text-xs text-slate-600 dark:text-slate-400">
                      <MathText as="span" text={q.content} />
                    </div>
                  </div>
                </li>
              );
            })}
          </ol>
        </div>
      )}
    </Modal>
  );
}
