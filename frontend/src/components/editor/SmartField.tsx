// Ô nhập thông minh: nhận chèn từ thanh công cụ Hóa học, dán ảnh (Ctrl/Cmd+V), kéo thả file ảnh.
import { useEffect, useMemo, useRef, useState, type ClipboardEvent, type DragEvent } from 'react';
import { flushSync } from 'react-dom';
import { applySnippet } from '../../lib/latex';
import { cn } from '../../lib/utils';
import { useFieldCtx, type FieldApi } from './FieldContext';

interface Props {
  value: string;
  onChange: (v: string) => void;
  multiline?: boolean;
  rows?: number;
  placeholder?: string;
  className?: string;
  maxLength?: number;
  allowImages?: boolean;
  autoFocus?: boolean;
}

export default function SmartField({
  value,
  onChange,
  multiline = false,
  rows = 4,
  placeholder,
  className,
  maxLength,
  allowImages = true,
  autoFocus,
}: Props) {
  const ctx = useFieldCtx();
  const ref = useRef<HTMLTextAreaElement | HTMLInputElement | null>(null);
  const valueRef = useRef(value);
  const changeRef = useRef(onChange);
  const [dragOver, setDragOver] = useState(false);
  useEffect(() => {
    valueRef.current = value;
    changeRef.current = onChange;
  });

  const api = useMemo<FieldApi>(() => {
    const place = (next: string, caret: number) => {
      valueRef.current = next;
      // Render đồng bộ để đặt con trỏ ngay (không phụ thuộc requestAnimationFrame,
      // vốn bị trì hoãn khi tab chạy nền hoặc khi gõ rất nhanh ngay sau khi bấm nút).
      flushSync(() => changeRef.current(next));
      const el = ref.current;
      if (!el) return;
      el.focus();
      el.setSelectionRange(caret, caret);
    };
    return {
      insert: (s) => {
        const el = ref.current;
        const v = valueRef.current;
        const start = el?.selectionStart ?? v.length;
        const end = el?.selectionEnd ?? v.length;
        const [next, caret] = applySnippet(v, start, end, s);
        place(next, caret);
      },
      insertText: (text) => {
        const el = ref.current;
        const v = valueRef.current;
        const start = el?.selectionStart ?? v.length;
        const end = el?.selectionEnd ?? v.length;
        place(v.slice(0, start) + text + v.slice(end), start + text.length);
      },
    };
  }, []);

  const insertImages = async (files: File[]) => {
    for (const f of files) {
      const name = await ctx.upload(f);
      if (name) api.insertText(multiline ? `\n![](${name})\n` : ` ![](${name}) `);
    }
  };

  const imageFiles = (list: FileList | null | undefined) =>
    Array.from(list ?? []).filter((f) => f.type.startsWith('image/') || /\.(png|jpe?g|gif|webp|bmp|svg|emf|wmf)$/i.test(f.name));

  const onPaste = (e: ClipboardEvent) => {
    if (!allowImages) return;
    const files = imageFiles(e.clipboardData?.files);
    if (files.length) {
      e.preventDefault();
      ctx.setActive(api);
      insertImages(files);
    }
  };

  const onDrop = (e: DragEvent) => {
    setDragOver(false);
    if (!allowImages) return;
    const files = imageFiles(e.dataTransfer?.files);
    if (files.length) {
      e.preventDefault();
      ref.current?.focus();
      insertImages(files);
    }
  };

  const common = {
    value,
    placeholder,
    maxLength,
    autoFocus,
    onFocus: () => ctx.setActive(api),
    onPaste,
    onDrop,
    onDragOver: (e: DragEvent) => {
      if (allowImages && e.dataTransfer?.types.includes('Files')) {
        e.preventDefault();
        setDragOver(true);
      }
    },
    onDragLeave: () => setDragOver(false),
    className: cn(
      'input font-mono text-[13px] leading-relaxed',
      dragOver && '!border-brand-500 !bg-brand-50/60 ring-2 ring-brand-500/30 dark:!bg-brand-500/10',
      className,
    ),
  };

  return multiline ? (
    <textarea
      {...common}
      ref={(el) => {
        ref.current = el;
      }}
      rows={rows}
      onChange={(e) => onChange(e.target.value)}
    />
  ) : (
    <input
      {...common}
      ref={(el) => {
        ref.current = el;
      }}
      onChange={(e) => onChange(e.target.value)}
    />
  );
}
