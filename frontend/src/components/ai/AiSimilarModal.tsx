// Giai đoạn 4: "Sinh câu tương tự (AI)" — cấu hình nhanh → AI sinh bản nháp → sửa tại chỗ → lưu vào ngân hàng.
import {
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  CheckSquare,
  Database,
  Loader2,
  Pencil,
  RefreshCw,
  Settings2,
  Sparkles,
  Square,
} from 'lucide-react';
import { useEffect, useRef, useState, type ReactNode } from 'react';
import { aiApi } from '../../api/ai';
import { questionsApi } from '../../api/questions';
import { useToast } from '../../context/ToastContext';
import { LEVELS, QTYPES } from '../../lib/constants';
import { cn } from '../../lib/utils';
import type { AiDraft, Category, AiMode, AiProvider, AiSettings, GenerateSimilarResult, OptionItem, QType, Question } from '../../types';
import { CategoryBadge, LevelBadge, QTypeBadge } from '../common/Badges';
import Modal from '../common/Modal';
import ChemToolbar from '../editor/ChemToolbar';
import { FieldProvider, useFieldCtx } from '../editor/FieldContext';
import QuestionPreview, { collectLatexErrors } from '../editor/QuestionPreview';
import SmartField from '../editor/SmartField';
import QuestionBody from '../questions/QuestionBody';

interface Props {
  source: Question | null;
  onClose: () => void;
  onOpenSettings: () => void;
  onSaved: () => void;
}

interface DraftState extends AiDraft {
  key: number;
  keep: boolean;
  editing: boolean;
  savedId?: string;
  error?: string;
}

const NEXT_LEVEL: Record<string, string> = { NB: 'TH', TH: 'VD', VD: 'VDC', VDC: 'VDC' };
const LEVEL_NAME = Object.fromEntries(LEVELS.map((l) => [l.value, l.label]));
const QTYPE_NAME = Object.fromEntries(QTYPES.map((t) => [t.value, t.label]));
const SHORT_MAX = 4;

const MODES: { value: AiMode; title: string; desc: (q: Question) => string }[] = [
  {
    value: 'equivalent',
    title: 'Tương đương hoàn toàn',
    desc: (q) => `Giữ dạng toán/lý thuyết và mức độ ${LEVEL_NAME[q.level]}; đổi chất hóa học và số liệu.`,
  },
  {
    value: 'harder',
    title: 'Nâng cấp tư duy',
    desc: (q) =>
      q.level === 'VDC'
        ? 'Câu gốc đã ở mức Vận dụng cao — AI sẽ tạo câu VDC khác, đòi hỏi suy luận sâu hơn.'
        : `Tăng 1 bậc: ${LEVEL_NAME[q.level]} → ${LEVEL_NAME[NEXT_LEVEL[q.level]]}.`,
  },
  { value: 'convert', title: 'Chuyển đổi dạng thức', desc: () => 'VD: 4 lựa chọn → Đúng/Sai 4 ý hoặc Trả lời ngắn.' },
  { value: 'custom', title: 'Yêu cầu riêng', desc: () => 'Tự gõ yêu cầu cho AI (đổi bối cảnh, thêm dữ kiện…).' },
];

export default function AiSimilarModal(props: Props) {
  return (
    <FieldProvider>
      <Inner {...props} />
    </FieldProvider>
  );
}

function Inner({ source, onClose, onOpenSettings, onSaved }: Props) {
  const { notify } = useToast();
  const { uploading } = useFieldCtx();
  const open = source != null;

  const [settings, setSettings] = useState<AiSettings | null>(null);
  const [provider, setProvider] = useState<AiProvider>('claude');
  const [count, setCount] = useState(2);
  const [mode, setMode] = useState<AiMode>('equivalent');
  const [target, setTarget] = useState<QType>('TF');
  const [instructions, setInstructions] = useState('');

  const [phase, setPhase] = useState<'config' | 'loading' | 'results'>('config');
  const [result, setResult] = useState<GenerateSimilarResult | null>(null);
  const [drafts, setDrafts] = useState<DraftState[]>([]);
  const [saving, setSaving] = useState(false);
  const runId = useRef(0);

  useEffect(() => {
    if (!source) return;
    runId.current++;
    setPhase('config');
    setResult(null);
    setDrafts([]);
    setMode('equivalent');
    setInstructions('');
    setTarget(source.qtype === 'MCQ' ? 'TF' : 'MCQ');
    aiApi
      .getSettings()
      .then((s) => {
        setSettings(s);
        const has = (p: AiProvider) => (p === 'claude' ? s.anthropic_key_set : s.gemini_key_set);
        setProvider(has(s.provider) ? s.provider : has('claude') ? 'claude' : has('gemini') ? 'gemini' : s.provider);
      })
      .catch((e) => notify((e as Error).message, 'error'));
  }, [source, notify]);

  if (!source) return null;

  const keySet = (p: AiProvider) => !!settings && (p === 'claude' ? settings.anthropic_key_set : settings.gemini_key_set);
  const modelOf = (p: AiProvider) => (settings ? (p === 'claude' ? settings.claude_model : settings.gemini_model) : '');
  const anyKey = keySet('claude') || keySet('gemini');

  const generate = async () => {
    if (mode === 'custom' && !instructions.trim()) return notify('Hãy gõ yêu cầu riêng cho AI.', 'error');
    const my = ++runId.current;
    setPhase('loading');
    try {
      const r = await aiApi.generateSimilar({
        question_id: source.id,
        count,
        mode,
        target_qtype: mode === 'convert' ? target : null,
        instructions,
        provider,
      });
      if (my !== runId.current) return;
      setResult(r);
      setDrafts(r.items.map((d, i) => ({ ...d, key: Date.now() + i, keep: true, editing: false })));
      setPhase('results');
    } catch (e) {
      if (my !== runId.current) return;
      notify((e as Error).message, 'error');
      setPhase(result ? 'results' : 'config');
    }
  };

  // Sửa nội dung => cảnh báo tự động của lần sinh trước không còn đúng; chỉ giữ kiểm tra trực tiếp (problemsOf + LaTeX)
  const EDIT_FIELDS = ['content', 'options', 'answer', 'solution', 'level'] as const;
  const patch = (key: number, p: Partial<DraftState>) =>
    setDrafts((cur) =>
      cur.map((d) =>
        d.key === key
          ? { ...d, ...p, savedId: p.savedId ?? d.savedId, warnings: EDIT_FIELDS.some((f) => f in p) ? [] : d.warnings }
          : d,
      ),
    );

  const problemsOf = (d: DraftState): string[] => {
    const out: string[] = [];
    if (!d.content.trim()) out.push('Đề bài đang trống.');
    if (d.qtype === 'MCQ') {
      if (d.options.length < 2 || d.options.some((o) => !o.content.trim())) out.push('Còn phương án để trống.');
      if (!d.options.some((o) => o.label === d.answer)) out.push('Chưa chọn đáp án đúng.');
    }
    if (d.qtype === 'TF' && (d.options.length !== 4 || d.options.some((o) => !o.content.trim()))) out.push('Cần đủ 4 mệnh đề.');
    if (d.qtype === 'SHORT') {
      if (!d.answer.trim()) out.push('Chưa có đáp số.');
      else if (d.answer.trim().length > SHORT_MAX) out.push(`Đáp số tối đa ${SHORT_MAX} ký tự.`);
    }
    return out;
  };

  const toSave = drafts.filter((d) => d.keep && !d.savedId);
  const blocked = toSave.filter((d) => problemsOf(d).length > 0);

  const save = async () => {
    if (!result || !toSave.length) return;
    if (blocked.length) {
      return notify(`Còn ${blocked.length} câu chưa hợp lệ — sửa lại hoặc bỏ chọn trước khi lưu.`, 'error');
    }
    if (uploading) return notify('Đang tải ảnh lên, vui lòng đợi…', 'info');
    const latexBad = toSave.filter((d) => collectLatexErrors(d).length > 0).length;
    if (latexBad && !window.confirm(`${latexBad} câu còn lỗi cú pháp LaTeX. Vẫn lưu?`)) return;
    setSaving(true);
    let ok = 0;
    for (const d of toSave) {
      try {
        const saved = await questionsApi.create({
          node_id: result.node_id,
          qtype: d.qtype,
          level: d.level,
          category: result.category,
          content: d.content,
          options: d.qtype === 'MCQ' || d.qtype === 'TF' ? d.options : [],
          answer: d.qtype === 'TF' ? '' : d.answer.trim(),
          solution: d.solution,
          images: [],
          tags: 'AI',
          source: `AI (${result.model}) từ ${source.smart_id}`,
          smart_id: null,
        });
        ok++;
        patch(d.key, { savedId: saved.smart_id, error: undefined, editing: false });
      } catch (e) {
        patch(d.key, { error: (e as Error).message });
      }
    }
    setSaving(false);
    if (ok) {
      notify(`Đã lưu ${ok} câu vào ngân hàng (nhánh ${source.node_path_code}).`);
      onSaved();
    }
  };

  const savedCount = drafts.filter((d) => d.savedId).length;

  const footer =
    phase === 'results' ? (
      <>
        <button className="btn-ghost mr-auto" onClick={() => setPhase('config')} disabled={saving}>
          <ArrowLeft className="h-4 w-4" /> Đổi yêu cầu
        </button>
        <button className="btn-outline" onClick={generate} disabled={saving}>
          <RefreshCw className="h-4 w-4" /> Sinh lại
        </button>
        <button className="btn-ghost" onClick={onClose}>
          {savedCount ? 'Đóng' : 'Hủy'}
        </button>
        <button className="btn-primary" onClick={save} disabled={saving || toSave.length === 0}>
          {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Database className="h-4 w-4" />}
          Lưu vào Ngân hàng{toSave.length ? ` (${toSave.length} câu)` : ''}
        </button>
      </>
    ) : (
      <>
        {settings && !anyKey && (
          <span className="mr-auto flex items-center gap-1.5 text-xs text-amber-700 dark:text-amber-300">
            <AlertTriangle className="h-3.5 w-3.5" /> Chưa có API key nào.
          </span>
        )}
        <button className="btn-ghost" onClick={onClose}>
          Hủy
        </button>
        <button className="btn-primary" onClick={generate} disabled={phase === 'loading' || !keySet(provider)}>
          {phase === 'loading' ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
          Sinh {count} câu
        </button>
      </>
    );

  return (
    <Modal
      open={open}
      onClose={onClose}
      size={phase === 'results' ? 'full' : 'lg'}
      title={
        <span className="flex items-center gap-2">
          <Sparkles className="h-4 w-4 text-violet-600 dark:text-violet-300" />
          Sinh câu tương tự (AI) từ <span className="smart-id">{source.smart_id}</span>
        </span>
      }
      bodyClassName={phase === 'results' ? 'flex min-h-0 flex-1 flex-col' : undefined}
      footer={footer}
    >
      {phase === 'results' && result ? (
        <>
          <div className="flex flex-wrap items-center gap-3 border-b border-slate-100 px-5 py-2.5 dark:border-ink-line/60">
            <span className="text-xs text-slate-500 dark:text-slate-400">
              {drafts.length} câu do <b className="text-slate-700 dark:text-slate-200">{result.provider === 'claude' ? 'Claude' : 'Gemini'}</b>{' '}
              <span className="font-mono">{result.model}</span> soạn · lưu vào nhánh{' '}
              <span className="smart-id">{source.node_path_code}</span>
            </span>
            <button
              className="btn-ghost !py-1 text-xs"
              onClick={() => {
                const all = drafts.filter((d) => !d.savedId).every((d) => d.keep);
                setDrafts((cur) => cur.map((d) => (d.savedId ? d : { ...d, keep: !all })));
              }}
            >
              <CheckSquare className="h-3.5 w-3.5" /> Chọn / bỏ chọn tất cả
            </button>
            <div className="ml-auto">
              <ChemToolbar />
            </div>
          </div>
          <div className="scroll-thin min-h-0 flex-1 space-y-4 overflow-y-auto bg-slate-50/70 px-5 py-4 dark:bg-ink/40">
            <p className="rounded-lg border border-violet-200 bg-violet-50/70 px-3 py-2 text-xs text-violet-800 dark:border-violet-500/30 dark:bg-violet-500/10 dark:text-violet-200">
              Nội dung do AI soạn có thể sai sót: hãy kiểm tra phản ứng, số liệu và đáp án trước khi lưu. Bấm <b>Sửa</b> để chỉnh tại chỗ.
            </p>
            {drafts.map((d, i) => (
              <DraftCard key={d.key} index={i} draft={d} category={result.category} problems={problemsOf(d)} onPatch={(p) => patch(d.key, p)} />
            ))}
          </div>
        </>
      ) : (
        <div className="space-y-5">
          <div className="rounded-xl border border-slate-200 bg-slate-50/60 p-3 dark:border-ink-line dark:bg-white/[0.03]">
            <div className="mb-2 flex flex-wrap items-center gap-1.5">
              <span className="text-xs font-semibold text-slate-500">Câu gốc</span>
              <LevelBadge level={source.level} />
              <QTypeBadge qtype={source.qtype} />
              <CategoryBadge category={source.category} />
              <span className="ml-auto truncate text-[11px] text-slate-400">{source.node_path.join(' › ')}</span>
            </div>
            <div className="max-h-40 overflow-y-auto scroll-thin">
              <QuestionBody question={source} compact />
            </div>
          </div>

          <Field title="Số lượng câu muốn tạo">
            <div className="inline-flex gap-1 rounded-lg bg-slate-100 p-1 dark:bg-white/5">
              {[1, 2, 3, 4, 5].map((n) => (
                <button
                  key={n}
                  onClick={() => setCount(n)}
                  className={cn(
                    'h-8 w-10 rounded-md text-sm font-semibold transition',
                    count === n
                      ? 'bg-white text-slate-900 shadow-soft dark:bg-ink-card dark:text-white'
                      : 'text-slate-500 hover:text-slate-800 dark:text-slate-400 dark:hover:text-slate-100',
                  )}
                >
                  {n}
                </button>
              ))}
            </div>
          </Field>

          <Field title="Chế độ biến đổi">
            <div className="grid gap-2 sm:grid-cols-2">
              {MODES.map((m) => (
                <button
                  key={m.value}
                  onClick={() => setMode(m.value)}
                  className={cn(
                    'rounded-xl border px-3.5 py-2.5 text-left transition',
                    mode === m.value
                      ? 'border-violet-500 bg-violet-50/70 ring-1 ring-violet-500/40 dark:border-violet-400 dark:bg-violet-500/10'
                      : 'border-slate-200 hover:border-slate-300 dark:border-ink-line dark:hover:border-slate-500',
                  )}
                >
                  <div className="text-sm font-semibold text-slate-900 dark:text-white">{m.title}</div>
                  <div className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">{m.desc(source)}</div>
                </button>
              ))}
            </div>
            {mode === 'convert' && (
              <div className="mt-3 flex flex-wrap items-center gap-2">
                <span className="text-xs text-slate-500">Chuyển thành:</span>
                {QTYPES.filter((t) => t.value !== source.qtype).map((t) => (
                  <button
                    key={t.value}
                    onClick={() => setTarget(t.value)}
                    className={cn(
                      'chip',
                      target === t.value && '!border-violet-500 !bg-violet-600 !text-white dark:!border-violet-400 dark:!bg-violet-500',
                    )}
                  >
                    {t.label}
                  </button>
                ))}
              </div>
            )}
          </Field>

          <Field title={mode === 'custom' ? 'Yêu cầu riêng (bắt buộc)' : 'Yêu cầu thêm (tùy chọn)'}>
            <textarea
              className="input min-h-[72px]"
              value={instructions}
              maxLength={2000}
              onChange={(e) => setInstructions(e.target.value)}
              placeholder={
                mode === 'custom'
                  ? 'VD: Đặt bối cảnh thực tiễn về xử lý nước thải công nghiệp, dùng kim loại khác sắt.'
                  : 'VD: Dùng kim loại nhóm IIA; đáp số là số nguyên…'
              }
            />
          </Field>

          <Field title="Nhà cung cấp">
            <div className="flex flex-wrap items-center gap-2">
              {(['claude', 'gemini'] as const).map((p) => (
                <button
                  key={p}
                  onClick={() => setProvider(p)}
                  disabled={!keySet(p)}
                  title={keySet(p) ? undefined : 'Chưa nhập API key'}
                  className={cn(
                    'chip disabled:cursor-not-allowed disabled:opacity-50',
                    provider === p && keySet(p) && '!border-violet-500 !bg-violet-600 !text-white dark:!border-violet-400 dark:!bg-violet-500',
                  )}
                >
                  {p === 'claude' ? 'Claude' : 'Gemini'} · <span className="font-mono">{modelOf(p)}</span>
                </button>
              ))}
              <button className="btn-ghost !py-1 text-xs" onClick={onOpenSettings}>
                <Settings2 className="h-3.5 w-3.5" /> Cài đặt AI
              </button>
            </div>
          </Field>

          {phase === 'loading' && (
            <div className="flex items-center gap-3 rounded-xl border border-violet-200 bg-violet-50/70 px-4 py-3 text-sm text-violet-800 dark:border-violet-500/30 dark:bg-violet-500/10 dark:text-violet-200">
              <Loader2 className="h-4 w-4 animate-spin" />
              AI đang soạn {count} câu và tự kiểm tra lời giải… thường mất 30 giây đến vài phút.
            </div>
          )}
        </div>
      )}
    </Modal>
  );
}

function Field({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section>
      <div className="label">{title}</div>
      {children}
    </section>
  );
}

function DraftCard({
  index,
  draft: d,
  category,
  problems,
  onPatch,
}: {
  index: number;
  draft: DraftState;
  category: Category;
  problems: string[];
  onPatch: (p: Partial<DraftState>) => void;
}) {
  const setOption = (i: number, p: Partial<OptionItem>) =>
    onPatch({ options: d.options.map((o, idx) => (idx === i ? { ...o, ...p } : o)) });
  const saved = !!d.savedId;
  const notes = [...problems, ...d.warnings.filter((w) => !problems.includes(w))];

  return (
    <article
      className={cn(
        'card overflow-hidden transition',
        saved && 'border-emerald-300 dark:border-emerald-500/40',
        !saved && !d.keep && 'opacity-60',
      )}
    >
      <header className="flex flex-wrap items-center gap-2 border-b border-slate-100 px-4 py-2.5 dark:border-ink-line/60">
        {saved ? (
          <span className="inline-flex items-center gap-1.5 text-sm font-semibold text-emerald-600 dark:text-emerald-300">
            <CheckCircle2 className="h-4 w-4" /> Đã lưu <span className="smart-id">{d.savedId}</span>
          </span>
        ) : (
          <button
            className="inline-flex items-center gap-1.5 text-sm font-semibold text-slate-800 dark:text-slate-100"
            onClick={() => onPatch({ keep: !d.keep })}
            title="Giữ lại câu này để lưu"
          >
            {d.keep ? <CheckSquare className="h-4 w-4 text-violet-600 dark:text-violet-300" /> : <Square className="h-4 w-4 text-slate-400" />}
            Câu mới {index + 1}
          </button>
        )}
        <QTypeBadge qtype={d.qtype} />
        {!saved && d.editing ? (
          <select
            className="input !w-auto !py-0.5 text-xs"
            value={d.level}
            onChange={(e) => onPatch({ level: e.target.value as DraftState['level'] })}
          >
            {LEVELS.map((l) => (
              <option key={l.value} value={l.value}>
                {l.label}
              </option>
            ))}
          </select>
        ) : (
          <LevelBadge level={d.level} />
        )}
        {!saved && (
          <button
            className={cn('btn-outline ml-auto !py-1 text-xs', d.editing && '!border-violet-400 !text-violet-700 dark:!text-violet-300')}
            onClick={() => onPatch({ editing: !d.editing })}
          >
            <Pencil className="h-3.5 w-3.5" /> {d.editing ? 'Xong' : 'Sửa'}
          </button>
        )}
      </header>

      {(notes.length > 0 || d.error) && !saved && (
        <ul className="space-y-0.5 border-b border-amber-100 bg-amber-50/70 px-4 py-2 text-xs text-amber-800 dark:border-amber-500/20 dark:bg-amber-500/10 dark:text-amber-200">
          {d.error && <li className="font-medium text-rose-600 dark:text-rose-300">• Lỗi khi lưu: {d.error}</li>}
          {notes.map((w) => (
            <li key={w}>• {w}</li>
          ))}
        </ul>
      )}

      <div className={cn('grid', d.editing && !saved && 'lg:grid-cols-2')}>
        {d.editing && !saved && (
          <div className="space-y-3 border-b border-slate-100 p-4 dark:border-ink-line/60 lg:border-b-0 lg:border-r">
            <div>
              <div className="label">{d.qtype === 'TF' ? 'Phần dẫn chung' : 'Đề bài'}</div>
              <SmartField multiline rows={5} value={d.content} onChange={(v) => onPatch({ content: v })} />
            </div>
            {d.qtype === 'MCQ' && (
              <div className="space-y-2">
                <div className="label">Phương án (bấm chữ cái để chọn đáp án đúng)</div>
                {d.options.map((o, i) => (
                  <div key={i} className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => onPatch({ answer: o.label })}
                      className={cn(
                        'flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border text-sm font-semibold',
                        d.answer === o.label
                          ? 'border-emerald-500 bg-emerald-500 text-white'
                          : 'border-slate-200 text-slate-600 dark:border-ink-line dark:text-slate-300',
                      )}
                    >
                      {o.label}
                    </button>
                    <SmartField value={o.content} onChange={(v) => setOption(i, { content: v })} />
                  </div>
                ))}
              </div>
            )}
            {d.qtype === 'TF' && (
              <div className="space-y-2">
                <div className="label">4 mệnh đề</div>
                {d.options.map((o, i) => (
                  <div key={i} className="flex items-center gap-2">
                    <span className="w-6 shrink-0 text-center text-sm font-semibold text-brand-700 dark:text-brand-300">{o.label})</span>
                    <SmartField value={o.content} onChange={(v) => setOption(i, { content: v })} />
                    <button
                      type="button"
                      onClick={() => setOption(i, { is_true: !o.is_true })}
                      className={cn(
                        'w-14 shrink-0 rounded-lg py-1.5 text-xs font-semibold',
                        o.is_true ? 'bg-emerald-500 text-white' : 'bg-rose-100 text-rose-700 dark:bg-rose-500/15 dark:text-rose-300',
                      )}
                    >
                      {o.is_true ? 'Đúng' : 'Sai'}
                    </button>
                  </div>
                ))}
              </div>
            )}
            {d.qtype === 'SHORT' && (
              <div>
                <div className="label">Đáp số (tối đa {SHORT_MAX} ký tự)</div>
                <input
                  className={cn('input !w-32 text-center font-mono', d.answer.trim().length > SHORT_MAX && '!border-rose-400')}
                  value={d.answer}
                  onChange={(e) => onPatch({ answer: e.target.value.replace(/\s/g, '') })}
                />
              </div>
            )}
            <div>
              <div className="label">{d.qtype === 'ESSAY' ? 'Hướng dẫn giải & thang điểm' : 'Lời giải chi tiết'}</div>
              <SmartField multiline rows={6} value={d.solution} onChange={(v) => onPatch({ solution: v })} />
            </div>
          </div>
        )}
        <div className="p-4">
          <QuestionPreview
            data={{ ...d, category, images: [] }}
            smartId={d.savedId ?? `Câu mới ${index + 1} — ${QTYPE_NAME[d.qtype]}`}
          />
        </div>
      </div>
    </article>
  );
}
