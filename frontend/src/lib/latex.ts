// Kiểm tra cú pháp LaTeX bằng chính KaTeX + tiện ích chèn mã vào ô nhập.
import katex from 'katex';

const MATH_RE = /\$\$([\s\S]+?)\$\$|\\\[([\s\S]+?)\\\]|\\\(([\s\S]+?)\\\)|\$((?:\\.|[^$\\\n])+?)\$/g;

/** Danh sách lỗi KaTeX trong văn bản (rỗng nếu hợp lệ). */
export function findLatexErrors(text: string): string[] {
  if (!text) return [];
  const errors: string[] = [];
  const stripped = text.replace(/\\\$/g, '');
  if ((stripped.match(/\$/g)?.length ?? 0) % 2 === 1) errors.push('Số dấu $ bị lẻ (thiếu $ đóng/mở).');
  for (const m of text.matchAll(MATH_RE)) {
    const tex = m[1] ?? m[2] ?? m[3] ?? m[4] ?? '';
    try {
      katex.renderToString(tex, { throwOnError: true, strict: 'ignore' });
    } catch (e) {
      const msg = (e as Error).message.replace(/^KaTeX parse error:\s*/, '');
      errors.push(`${msg} — trong “${tex.length > 40 ? tex.slice(0, 40) + '…' : tex}”`);
    }
  }
  return errors;
}

/** Con trỏ đang nằm trong một cặp $...$ ? (đếm số $ chưa thoát trước vị trí) */
export function isInsideMath(text: string, pos: number): boolean {
  const before = text.slice(0, pos).replace(/\\\$/g, '');
  const dollars = before.match(/\$/g)?.length ?? 0;
  return dollars % 2 === 1;
}

export interface Snippet {
  before: string;
  after?: string;
  /** true: là mã toán — tự bọc $...$ nếu con trỏ không ở trong công thức */
  math?: boolean;
}

/** Chèn snippet tại vùng chọn; trả về [giá trị mới, vị trí con trỏ mới]. */
export function applySnippet(value: string, start: number, end: number, s: Snippet): [string, number] {
  const selected = value.slice(start, end);
  let before = s.before;
  let after = s.after ?? '';
  if (s.math && !isInsideMath(value, start)) {
    before = '$' + before;
    after = after + '$';
  }
  const next = value.slice(0, start) + before + selected + after + value.slice(end);
  const caret = start + before.length + selected.length;
  return [next, caret];
}
