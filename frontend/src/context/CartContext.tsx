// Giỏ đề thi đang soạn — lưu ở localStorage để không mất khi tải lại trang.
import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react';
import type { Question } from '../types';

interface CartCtx {
  items: Question[];
  title: string;
  setTitle: (t: string) => void;
  has: (id: number) => boolean;
  add: (q: Question) => void;
  addMany: (qs: Question[]) => number;
  remove: (id: number) => void;
  toggle: (q: Question) => void;
  setItems: (items: Question[]) => void;
  refreshItems: (fresh: Question[]) => void;
  /** Thay câu `oldId` bằng `q` tại đúng vị trí (Đổi câu tương đương) */
  replace: (oldId: number, q: Question) => void;
  clear: () => void;
  /** Tùy chọn "Ưu tiên câu ít dùng nhất" (dùng chung cho Ma trận & Đổi câu) */
  preferLeastUsed: boolean;
  setPreferLeastUsed: (v: boolean) => void;
}

const Ctx = createContext<CartCtx | null>(null);
const KEY = 'chembank.cart.v1';

function load(): { items: Question[]; title: string } {
  try {
    const raw = localStorage.getItem(KEY);
    if (raw) {
      const parsed = JSON.parse(raw);
      return { items: Array.isArray(parsed.items) ? parsed.items : [], title: parsed.title ?? '' };
    }
  } catch {
    /* ignore */
  }
  return { items: [], title: '' };
}

export function CartProvider({ children }: { children: ReactNode }) {
  const initial = useMemo(load, []);
  const [items, setItems] = useState<Question[]>(initial.items);
  const [title, setTitle] = useState<string>(initial.title);

  useEffect(() => {
    localStorage.setItem(KEY, JSON.stringify({ items, title }));
  }, [items, title]);

  const ids = useMemo(() => new Set(items.map((q) => q.id)), [items]);
  const has = useCallback((id: number) => ids.has(id), [ids]);

  const add = useCallback((q: Question) => {
    setItems((cur) => (cur.some((x) => x.id === q.id) ? cur : [...cur, q]));
  }, []);

  const addMany = useCallback(
    (qs: Question[]) => {
      const fresh = qs.filter((q) => !ids.has(q.id));
      if (fresh.length) setItems((cur) => [...cur, ...fresh.filter((q) => !cur.some((x) => x.id === q.id))]);
      return fresh.length;
    },
    [ids],
  );

  const remove = useCallback((id: number) => setItems((cur) => cur.filter((x) => x.id !== id)), []);

  const toggle = useCallback(
    (q: Question) => setItems((cur) => (cur.some((x) => x.id === q.id) ? cur.filter((x) => x.id !== q.id) : [...cur, q])),
    [],
  );

  // Cập nhật bản sao câu hỏi trong giỏ (sau khi sửa / số lần dùng thay đổi)
  const refreshItems = useCallback((fresh: Question[]) => {
    if (!fresh.length) return;
    const map = new Map(fresh.map((q) => [q.id, q]));
    setItems((cur) => (cur.some((x) => map.has(x.id)) ? cur.map((x) => map.get(x.id) ?? x) : cur));
  }, []);

  const replace = useCallback((oldId: number, q: Question) => {
    setItems((cur) => cur.map((x) => (x.id === oldId ? q : x)));
  }, []);

  const clear = useCallback(() => {
    setItems([]);
    setTitle('');
  }, []);

  const [preferLeastUsed, setPreferLeastUsed] = useState<boolean>(
    () => localStorage.getItem('chembank.preferLeastUsed') !== '0',
  );
  useEffect(() => {
    localStorage.setItem('chembank.preferLeastUsed', preferLeastUsed ? '1' : '0');
  }, [preferLeastUsed]);

  const value = {
    items, title, setTitle, has, add, addMany, remove, toggle, setItems, refreshItems, replace, clear,
    preferLeastUsed, setPreferLeastUsed,
  };
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useCart(): CartCtx {
  const v = useContext(Ctx);
  if (!v) throw new Error('useCart must be used inside CartProvider');
  return v;
}
