// Hiển thị văn bản trộn công thức + ảnh nội tuyến.
// Hỗ trợ: $...$, $$...$$, \(...\), \[...\], \ce{...} đứng riêng, và ảnh `![](tên_file)` (ảnh trong data/images).
import katex from 'katex';
import { memo, useMemo } from 'react';
import { cn } from '../../lib/utils';

const TOKEN_RE =
  /(!\[[^\]]*\]\([A-Za-z0-9_.-]+\)|\$\$[\s\S]+?\$\$|\\\[[\s\S]+?\\\]|\\\([\s\S]+?\\\)|\$(?:\\.|[^$\\\n])+?\$|\\ce\{(?:[^{}]|\{[^{}]*\})*\})/g;
const IMG_RE = /^!\[([^\]]*)\]\(([A-Za-z0-9_.-]+)\)$/;

function escapeHtml(s: string): string {
  return s
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/\n/g, '<br/>');
}

function renderMath(tex: string, display: boolean): string {
  try {
    return katex.renderToString(tex, { displayMode: display, throwOnError: false, strict: 'ignore', output: 'html' });
  } catch {
    return `<span class="math-error">${escapeHtml(tex)}</span>`;
  }
}

export function renderMixed(text: string): string {
  if (!text) return '';
  let html = '';
  let last = 0;
  for (const m of text.matchAll(TOKEN_RE)) {
    const idx = m.index ?? 0;
    html += escapeHtml(text.slice(last, idx));
    const tok = m[0];
    const img = IMG_RE.exec(tok);
    if (img) {
      html += `<img class="q-img" src="/images/${encodeURIComponent(img[2])}" alt="${escapeHtml(img[1])}" loading="lazy"/>`;
    } else if (tok.startsWith('$$')) html += renderMath(tok.slice(2, -2), true);
    else if (tok.startsWith('\\[')) html += renderMath(tok.slice(2, -2), true);
    else if (tok.startsWith('\\(')) html += renderMath(tok.slice(2, -2), false);
    else if (tok.startsWith('$')) html += renderMath(tok.slice(1, -1), false);
    else html += renderMath(tok, false); // \ce{...}
    last = idx + tok.length;
  }
  html += escapeHtml(text.slice(last));
  return html;
}

interface Props {
  text: string;
  className?: string;
  as?: 'div' | 'span';
}

function MathTextImpl({ text, className, as = 'div' }: Props) {
  const html = useMemo(() => renderMixed(text), [text]);
  const Tag = as;
  return <Tag className={cn('math-text', className)} dangerouslySetInnerHTML={{ __html: html }} />;
}

const MathText = memo(MathTextImpl);
export default MathText;
