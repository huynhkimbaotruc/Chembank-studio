// Thanh công cụ gõ nhanh ký hiệu Hóa học: 1 click chèn mã LaTeX chuẩn vào ô đang focus.
// Mã "toán" tự được bọc $...$ nếu con trỏ chưa nằm trong công thức.
import { ImagePlus, Loader2 } from 'lucide-react';
import { useRef, type ReactNode } from 'react';
import type { Snippet } from '../../lib/latex';
import { cn } from '../../lib/utils';
import { useFieldCtx } from './FieldContext';

interface Tool {
  label: ReactNode;
  title: string;
  snippet: Snippet;
  wide?: boolean;
}

const GROUPS: { name: string; tools: Tool[] }[] = [
  {
    name: 'Chỉ số',
    tools: [
      { label: <span>X<sub>2</sub></span>, title: 'Chỉ số dưới  _{ }', snippet: { before: '_{', after: '}', math: true } },
      { label: <span>X<sup>2</sup></span>, title: 'Chỉ số trên  ^{ }', snippet: { before: '^{', after: '}', math: true } },
      { label: <span>X<sup>2+</sup></span>, title: 'Điện tích ion  ^{2+}', snippet: { before: '^{2+}', math: true } },
      { label: <span>X<sup>−</sup></span>, title: 'Điện tích âm  ^{-}', snippet: { before: '^{-}', math: true } },
      { label: '°', title: 'Độ  ^\\circ', snippet: { before: '^\\circ', math: true } },
    ],
  },
  {
    name: 'Phản ứng',
    tools: [
      { label: '→', title: 'Mũi tên phản ứng có điều kiện  \\xrightarrow{ }', snippet: { before: '\\xrightarrow{', after: '}', math: true } },
      { label: <span>→<sup className="text-[9px]">t°</sup></span>, title: '\\xrightarrow{t^\\circ}', snippet: { before: '\\xrightarrow{t^\\circ} ', math: true } },
      {
        label: <span>→<sup className="text-[9px]">xt,t°</sup></span>,
        title: '\\xrightarrow{xt,\\ t^\\circ}',
        snippet: { before: '\\xrightarrow{xt,\\ t^\\circ} ', math: true },
        wide: true,
      },
      { label: '⇌', title: 'Thuận nghịch  \\rightleftharpoons', snippet: { before: '\\rightleftharpoons ', math: true } },
      { label: '↓', title: 'Kết tủa  \\downarrow', snippet: { before: '\\downarrow ', math: true } },
      { label: '↑', title: 'Bay hơi  \\uparrow', snippet: { before: '\\uparrow ', math: true } },
    ],
  },
  {
    name: 'Trạng thái',
    tools: ['s', 'l', 'g', 'aq'].map((s) => ({
      label: `(${s})`,
      title: `Trạng thái (${s})`,
      snippet: { before: `\\text{(${s})}`, math: true },
    })),
  },
  {
    name: 'Toán',
    tools: [
      { label: <span className="text-[11px]">a⁄b</span>, title: 'Phân số  \\frac{ }{ }', snippet: { before: '\\frac{', after: '}{}', math: true } },
      {
        label: <span className="text-[13px]">{'{'}≡</span>,
        title: 'Hệ phương trình  \\begin{cases} … \\end{cases}',
        snippet: { before: '\\begin{cases} ', after: ' \\\\  \\end{cases}', math: true },
      },
      { label: 'Δ', title: '\\Delta', snippet: { before: '\\Delta ', math: true } },
      { label: '·', title: 'Nhân  \\cdot', snippet: { before: ' \\cdot ', math: true } },
      { label: '⇒', title: 'Suy ra  \\Rightarrow', snippet: { before: ' \\Rightarrow ', math: true } },
    ],
  },
  {
    name: 'Khung',
    tools: [
      { label: <span className="font-mono text-[11px]">\ce</span>, title: 'Công thức hóa học mhchem  \\ce{ }', snippet: { before: '\\ce{', after: '}', math: true } },
      { label: <span className="font-mono text-[11px]">$x$</span>, title: 'Công thức trong dòng  $ … $', snippet: { before: '$', after: '$' } },
      { label: <span className="font-mono text-[11px]">$$</span>, title: 'Công thức riêng dòng  $$ … $$', snippet: { before: '\n$$', after: '$$\n' } },
    ],
  },
];

export default function ChemToolbar() {
  const ctx = useFieldCtx();
  const fileRef = useRef<HTMLInputElement>(null);

  const run = (s: Snippet) => ctx.getActive()?.insert(s);

  return (
    <div className="flex flex-wrap items-center gap-x-3 gap-y-1.5 rounded-xl border border-slate-200 bg-white/95 px-2.5 py-2 shadow-soft backdrop-blur dark:border-ink-line dark:bg-ink-card/95">
      {GROUPS.map((g) => (
        <div key={g.name} className="flex items-center gap-0.5">
          <span className="mr-1 hidden text-[10px] font-semibold uppercase tracking-wide text-slate-400 xl:inline">{g.name}</span>
          {g.tools.map((t, i) => (
            <button
              key={i}
              type="button"
              title={t.title}
              // giữ focus ở ô đang soạn
              onMouseDown={(e) => e.preventDefault()}
              onClick={() => run(t.snippet)}
              className={cn(
                'flex h-7 items-center justify-center rounded-md px-1.5 text-[13px] text-slate-700 transition hover:bg-brand-50 hover:text-brand-700 dark:text-slate-200 dark:hover:bg-brand-500/15 dark:hover:text-brand-200',
                t.wide ? 'min-w-[3.25rem]' : 'min-w-[1.9rem]',
              )}
            >
              {t.label}
            </button>
          ))}
        </div>
      ))}
      <div className="ml-auto flex items-center gap-1">
        <button
          type="button"
          className="btn-outline !px-2 !py-1 text-xs"
          onMouseDown={(e) => e.preventDefault()}
          onClick={() => fileRef.current?.click()}
          title="Chèn ảnh vào ô đang soạn (hoặc Ctrl+V / kéo thả ảnh trực tiếp)"
        >
          {ctx.uploading ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <ImagePlus className="h-3.5 w-3.5" />}
          Ảnh
        </button>
        <input
          ref={fileRef}
          type="file"
          accept="image/*,.emf,.wmf"
          multiple
          className="hidden"
          onChange={async (e) => {
            const files = Array.from(e.target.files ?? []);
            e.target.value = '';
            const field = ctx.getActive();
            for (const f of files) {
              const name = await ctx.upload(f);
              if (name) field?.insertText(`\n![](${name})\n`);
            }
          }}
        />
      </div>
    </div>
  );
}
