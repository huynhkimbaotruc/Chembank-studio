// Ngữ cảnh soạn thảo: theo dõi ô nhập đang được focus (để thanh công cụ Hóa học chèn vào đúng chỗ)
// và cung cấp hàm tải ảnh dùng chung cho dán clipboard / kéo thả / chọn file.
import { createContext, useCallback, useContext, useMemo, useRef, useState, type ReactNode } from 'react';
import { imagesApi } from '../../api/images';
import { useToast } from '../../context/ToastContext';
import type { Snippet } from '../../lib/latex';

export interface FieldApi {
  insert: (s: Snippet) => void;
  insertText: (text: string) => void;
}

interface Ctx {
  setActive: (api: FieldApi) => void;
  getActive: () => FieldApi | null;
  upload: (file: File) => Promise<string | null>;
  uploading: number;
}

const FieldCtx = createContext<Ctx | null>(null);

export function FieldProvider({ children }: { children: ReactNode }) {
  const { notify } = useToast();
  const active = useRef<FieldApi | null>(null);
  const [uploading, setUploading] = useState(0);

  const upload = useCallback(
    async (file: File) => {
      if (!file.type.startsWith('image/') && !/\.(png|jpe?g|gif|webp|bmp|svg|tiff?|emf|wmf)$/i.test(file.name)) {
        notify(`“${file.name}” không phải file ảnh.`, 'error');
        return null;
      }
      setUploading((n) => n + 1);
      try {
        // Ảnh dán từ clipboard thường không có tên -> đặt tên theo loại MIME
        const named = file.name && file.name !== 'image.png' ? file : new File([file], `clipboard.${file.type.split('/')[1] || 'png'}`, { type: file.type });
        const r = await imagesApi.upload(named);
        if (r.warning) notify(r.warning, 'info');
        return r.filename;
      } catch (e) {
        notify((e as Error).message, 'error');
        return null;
      } finally {
        setUploading((n) => n - 1);
      }
    },
    [notify],
  );

  const value = useMemo<Ctx>(
    () => ({
      setActive: (api) => {
        active.current = api;
      },
      getActive: () => active.current,
      upload,
      uploading,
    }),
    [upload, uploading],
  );
  return <FieldCtx.Provider value={value}>{children}</FieldCtx.Provider>;
}

export function useFieldCtx(): Ctx {
  const v = useContext(FieldCtx);
  if (!v) throw new Error('useFieldCtx must be used inside FieldProvider');
  return v;
}
