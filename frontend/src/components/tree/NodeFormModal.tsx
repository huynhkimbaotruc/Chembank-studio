import { useEffect, useState } from 'react';
import { taxonomyApi } from '../../api/taxonomy';
import { useToast } from '../../context/ToastContext';
import { TREE_LEVEL_LABELS } from '../../lib/constants';
import { suggestCode } from '../../lib/tree';
import type { Category, TreeNode } from '../../types';
import Modal from '../common/Modal';

export type NodeFormState =
  | { mode: 'create'; parent: TreeNode | null; siblings: TreeNode[] }
  | { mode: 'edit'; node: TreeNode };

interface Props {
  state: NodeFormState | null;
  onClose: () => void;
  onSaved: () => void;
}

export default function NodeFormModal({ state, onClose, onSaved }: Props) {
  const { notify } = useToast();
  const [name, setName] = useState('');
  const [code, setCode] = useState('');
  const [kind, setKind] = useState<Category | ''>('');
  const [updateIds, setUpdateIds] = useState(true);
  const [busy, setBusy] = useState(false);

  const level = state ? (state.mode === 'edit' ? state.node.level : (state.parent?.level ?? 0) + 1) : 1;

  useEffect(() => {
    if (!state) return;
    if (state.mode === 'edit') {
      setName(state.node.name);
      setCode(state.node.code);
      setKind(state.node.kind ?? '');
    } else {
      const suggested = suggestCode(level, state.siblings);
      setName(level === 5 ? (suggested === 'BT' ? 'Bài tập' : 'Lý thuyết') : '');
      setCode(suggested);
      setKind(level === 5 && (suggested === 'LT' || suggested === 'BT') ? suggested : '');
    }
    setUpdateIds(true);
  }, [state, level]);

  if (!state) return null;
  const codeChanged = state.mode === 'edit' && code.trim().toUpperCase() !== state.node.code;

  const submit = async () => {
    if (!name.trim() || !code.trim()) {
      notify('Vui lòng nhập tên và mã viết tắt.', 'error');
      return;
    }
    setBusy(true);
    try {
      const payload = { name: name.trim(), code: code.trim().toUpperCase(), kind: kind || null };
      if (state.mode === 'create') {
        await taxonomyApi.create({ ...payload, parent_id: state.parent?.id ?? null });
        notify('Đã thêm nhánh mới.');
      } else {
        await taxonomyApi.update(state.node.id, { ...payload, update_smart_ids: codeChanged && updateIds });
        notify('Đã cập nhật nhánh.');
      }
      onSaved();
      onClose();
    } catch (e) {
      notify((e as Error).message, 'error');
    } finally {
      setBusy(false);
    }
  };

  const title =
    state.mode === 'create'
      ? `Thêm ${TREE_LEVEL_LABELS[level] ?? 'nhánh'}${state.parent ? ` vào “${state.parent.name}”` : ''}`
      : `Sửa nhánh — ${TREE_LEVEL_LABELS[level]}`;

  return (
    <Modal
      open
      title={title}
      onClose={onClose}
      size="sm"
      footer={
        <>
          <button className="btn-ghost" onClick={onClose}>
            Hủy
          </button>
          <button className="btn-primary" onClick={submit} disabled={busy}>
            {state.mode === 'create' ? 'Thêm' : 'Lưu'}
          </button>
        </>
      }
    >
      <form
        className="space-y-4"
        onSubmit={(e) => {
          e.preventDefault();
          submit();
        }}
      >
        <div>
          <label className="label">Tên hiển thị</label>
          <input className="input" autoFocus value={name} onChange={(e) => setName(e.target.value)} placeholder="VD: Chương 2. Nitrogen và sulfur" />
        </div>
        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className="label">Mã viết tắt</label>
            <input
              className="input font-mono uppercase"
              value={code}
              maxLength={16}
              onChange={(e) => setCode(e.target.value.toUpperCase().replace(/[^A-Z0-9]/g, ''))}
              placeholder="VD: C02"
            />
          </div>
          <div>
            <label className="label">Phân loại LT/BT</label>
            <select className="input" value={kind} onChange={(e) => setKind(e.target.value as Category | '')}>
              <option value="">— Không —</option>
              <option value="LT">Lý thuyết (LT)</option>
              <option value="BT">Bài tập (BT)</option>
            </select>
          </div>
        </div>
        <p className="text-xs text-slate-500 dark:text-slate-400">
          Mã viết tắt được ghép thành Smart ID, VD: <span className="smart-id">H11-C02-B03-D01-LT-0001</span>. Chỉ dùng A–Z, 0–9.
        </p>
        {codeChanged && (
          <label className="flex items-start gap-2 rounded-lg bg-amber-50 p-3 text-xs text-amber-800 dark:bg-amber-500/10 dark:text-amber-200">
            <input type="checkbox" className="mt-0.5" checked={updateIds} onChange={(e) => setUpdateIds(e.target.checked)} />
            <span>
              Cập nhật lại Smart ID (dạng tự động) của mọi câu hỏi trong nhánh theo mã mới. Bỏ chọn để giữ nguyên ID cũ
              (an toàn nếu ID đã được in trong đề).
            </span>
          </label>
        )}
        <button type="submit" className="hidden" />
      </form>
    </Modal>
  );
}
