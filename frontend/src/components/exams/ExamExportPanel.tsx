// Trộn đề theo cấu trúc THPT 2025 & xuất Word (.docx, công thức Equation gốc).
import { Download, FileArchive, FileText, KeyRound, Loader2, RotateCcw, Save, Shuffle } from 'lucide-react';
import { useEffect, useMemo, useState, type ReactNode } from 'react';
import { downloadFile, examsApi } from '../../api/exams';
import { useToast } from '../../context/ToastContext';
import { DEFAULT_ATOMIC_MASSES, PART_LABELS, QTYPE_PART } from '../../lib/constants';
import { cn } from '../../lib/utils';
import type { ExamDetail, ExamSettings } from '../../types';
import MathText from '../common/MathText';

interface Props {
  exam: ExamDetail;
  onChanged: (exam: ExamDetail) => void;
}

const HEADER_STORE = 'chembank.examHeader.v1';
const HEADER_KEYS = ['so_gd', 'truong', 'ky_thi', 'mon', 'thoi_gian', 'nam_hoc'] as const;
const ROMAN = ['', 'I', 'II', 'III', 'IV'];

/** Thiết lập của đề; nếu header còn là mẫu "..." thì điền theo lần xuất trước (tên Sở/Trường dùng lại). */
function initialSettings(exam: ExamDetail): ExamSettings {
  const s = { ...exam.settings };
  const untouched = s.so_gd.includes('...') && s.truong.includes('...');
  if (untouched) {
    try {
      const saved = JSON.parse(localStorage.getItem(HEADER_STORE) ?? 'null');
      if (saved) for (const k of HEADER_KEYS) if (saved[k]) s[k] = saved[k];
    } catch {
      /* ignore */
    }
  }
  return s;
}

const parseCodes = (t: string) => Array.from(new Set(t.split(/[\s,;]+/).map((c) => c.trim()).filter(Boolean)));

export default function ExamExportPanel({ exam, onChanged }: Props) {
  const { notify } = useToast();
  const [s, setS] = useState<ExamSettings>(() => initialSettings(exam));
  const [codesText, setCodesText] = useState(() => (exam.settings.codes.length ? exam.settings.codes.join(', ') : '101, 102, 103, 104'));
  const [busy, setBusy] = useState<string | null>(null);
  const [dirty, setDirty] = useState(false);

  useEffect(() => {
    setS(initialSettings(exam));
    setCodesText(exam.settings.codes.length ? exam.settings.codes.join(', ') : '101, 102, 103, 104');
    setDirty(false);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [exam.id]);

  const set = <K extends keyof ExamSettings>(k: K, v: ExamSettings[K]) => {
    setS((cur) => ({ ...cur, [k]: v }));
    setDirty(true);
  };

  const codes = parseCodes(codesText);
  const badCodes = codes.filter((c) => !/^[A-Za-z0-9]{1,8}$/.test(c));
  const variantCodes = exam.variants.map((v) => v.code);
  const codesChanged = codes.join(',') !== variantCodes.join(',');

  const structure = useMemo(() => {
    const c: Record<number, number> = {};
    for (const q of exam.questions) c[QTYPE_PART[q.qtype]] = (c[QTYPE_PART[q.qtype]] ?? 0) + 1;
    return c;
  }, [exam.questions]);

  const payload = (): ExamSettings => ({ ...s, codes });

  const rememberHeader = () =>
    localStorage.setItem(HEADER_STORE, JSON.stringify(Object.fromEntries(HEADER_KEYS.map((k) => [k, s[k]]))));

  const save = async (silent = false) => {
    const ex = await examsApi.saveSettings(exam.id, payload());
    rememberHeader();
    setDirty(false);
    onChanged(ex);
    if (!silent) notify('Đã lưu thiết lập xuất đề.');
    return ex;
  };

  const run = async (key: string, fn: () => Promise<void>) => {
    setBusy(key);
    try {
      await fn();
    } catch (e) {
      notify((e as Error).message, 'error');
    } finally {
      setBusy(null);
    }
  };

  const shuffle = () =>
    run('shuffle', async () => {
      if (!codes.length) throw new Error('Hãy nhập ít nhất một mã đề.');
      if (variantCodes.length && !window.confirm(`Trộn lại sẽ thay thế các mã đề cũ (${variantCodes.join(', ')}). Tiếp tục?`))
        return;
      const ex = await examsApi.shuffle(exam.id, payload());
      rememberHeader();
      setDirty(false);
      onChanged(ex);
      notify(`Đã trộn ${ex.variants.length} mã đề: ${ex.variants.map((v) => v.code).join(', ')}.`);
    });

  const download = (key: string, url: string) =>
    run(key, async () => {
      if (dirty) await save(true); // header / nguyên tử khối mới nhất
      await downloadFile(url);
    });

  return (
    <div className="space-y-4">
      {/* Cấu trúc đề */}
      <div className="flex flex-wrap gap-1.5">
        {[1, 2, 3, 4].map((p) =>
          structure[p] ? (
            <span key={p} className="badge-muted">
              {PART_LABELS[p]}: <b>{structure[p]}</b> câu
            </span>
          ) : null,
        )}
      </div>

      <Section title="Tiêu đề đề thi (khung Sở GD&ĐT / Trường / Mã đề)">
        <div className="grid gap-3 sm:grid-cols-2">
          <Field label="Sở Giáo dục và Đào tạo">
            <input className="input" value={s.so_gd} onChange={(e) => set('so_gd', e.target.value)} />
          </Field>
          <Field label="Trường">
            <input className="input" value={s.truong} onChange={(e) => set('truong', e.target.value)} />
          </Field>
          <Field label="Kỳ thi / Bài kiểm tra">
            <input className="input" value={s.ky_thi} onChange={(e) => set('ky_thi', e.target.value)} placeholder="ĐỀ KIỂM TRA GIỮA HỌC KỲ I" />
          </Field>
          <Field label="Năm học">
            <input className="input" value={s.nam_hoc} onChange={(e) => set('nam_hoc', e.target.value)} placeholder="2025 – 2026" />
          </Field>
          <Field label="Môn">
            <input className="input" value={s.mon} onChange={(e) => set('mon', e.target.value)} />
          </Field>
          <Field label="Thời gian làm bài">
            <input className="input" value={s.thoi_gian} onChange={(e) => set('thoi_gian', e.target.value)} />
          </Field>
        </div>
      </Section>

      <Section
        title="Bảng nguyên tử khối"
        right={
          <label className="inline-flex cursor-pointer items-center gap-2 text-xs font-normal text-slate-600 dark:text-slate-300">
            <input type="checkbox" checked={s.show_atomic_masses} onChange={(e) => set('show_atomic_masses', e.target.checked)} />
            Chèn dưới tiêu đề đề thi
          </label>
        }
      >
        <div className={cn(!s.show_atomic_masses && 'pointer-events-none opacity-50')}>
          <textarea
            className="input min-h-[64px] text-[13px]"
            value={s.atomic_masses}
            onChange={(e) => set('atomic_masses', e.target.value)}
          />
          <div className="mt-1.5 flex items-start justify-between gap-3">
            <div className="text-xs italic text-slate-500 dark:text-slate-400">
              <b>Cho biết nguyên tử khối:</b> <MathText as="span" text={s.atomic_masses} />
            </div>
            <button className="btn-ghost shrink-0 !py-1 text-xs" onClick={() => set('atomic_masses', DEFAULT_ATOMIC_MASSES)}>
              <RotateCcw className="h-3.5 w-3.5" /> Mẫu chuẩn Bộ GD&ĐT
            </button>
          </div>
        </div>
      </Section>

      <Section title="Trộn đề (cấu trúc thi tốt nghiệp THPT từ 2025)">
        <Field label="Danh sách mã đề">
          <input
            className={cn('input font-mono', badCodes.length > 0 && '!border-rose-400')}
            value={codesText}
            onChange={(e) => {
              setCodesText(e.target.value);
              setDirty(true);
            }}
            placeholder="101, 102, 103, 104"
          />
        </Field>
        <p className="mt-1 text-[11px] text-slate-400">
          {badCodes.length
            ? `Mã không hợp lệ: ${badCodes.join(', ')} (chỉ chữ/số, tối đa 8 ký tự)`
            : `${codes.length} mã đề · câu hỏi được nhóm Phần I → IV, đảo thứ tự trong từng phần`}
        </p>
        <div className="mt-3 grid gap-2 sm:grid-cols-3">
          <Toggle checked={s.shuffle_questions} onChange={(v) => set('shuffle_questions', v)} label="Đảo vị trí câu trong từng phần" />
          <Toggle
            checked={s.shuffle_mcq_options}
            onChange={(v) => set('shuffle_mcq_options', v)}
            label="Đảo 4 phương án A, B, C, D (Phần I)"
            hint="Câu có phương án kiểu “Cả A và B” được giữ nguyên"
          />
          <Toggle
            checked={s.shuffle_tf_statements}
            onChange={(v) => set('shuffle_tf_statements', v)}
            label="Đảo 4 ý a, b, c, d (Phần II)"
          />
        </div>
        <div className="mt-3 flex flex-wrap items-center gap-2">
          <button className="btn-primary" onClick={shuffle} disabled={!!busy || !codes.length || badCodes.length > 0}>
            {busy === 'shuffle' ? <Loader2 className="h-4 w-4 animate-spin" /> : <Shuffle className="h-4 w-4" />}
            {variantCodes.length ? 'Trộn lại' : 'Trộn'} {codes.length} mã đề
          </button>
          <button className="btn-outline" onClick={() => run('save', () => save().then(() => undefined))} disabled={!!busy || !dirty}>
            {busy === 'save' ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />} Lưu thiết lập
          </button>
          {variantCodes.length > 0 && codesChanged && (
            <span className="text-xs text-amber-600 dark:text-amber-300">Danh sách mã đề đã đổi — bấm “Trộn lại” để cập nhật.</span>
          )}
        </div>
      </Section>

      <Section title="Xuất file Word (.docx — công thức Equation gốc, A4, Times New Roman 12)">
        <div className="flex flex-wrap gap-2">
          <button
            className="btn-primary"
            onClick={() => download('zip', examsApi.zipUrl(exam.id))}
            disabled={!!busy}
            title="Đề gốc + từng mã đề + đáp án & hướng dẫn giải"
          >
            {busy === 'zip' ? <Loader2 className="h-4 w-4 animate-spin" /> : <FileArchive className="h-4 w-4" />}
            Tải trọn bộ (.zip)
          </button>
          <button className="btn-outline" onClick={() => download('goc', examsApi.docxUrl(exam.id, 'goc'))} disabled={!!busy}>
            {busy === 'goc' ? <Loader2 className="h-4 w-4 animate-spin" /> : <FileText className="h-4 w-4" />} Đề gốc
          </button>
          {variantCodes.map((c) => (
            <button key={c} className="btn-outline" onClick={() => download(c, examsApi.docxUrl(exam.id, c))} disabled={!!busy}>
              {busy === c ? <Loader2 className="h-4 w-4 animate-spin" /> : <Download className="h-4 w-4" />} Mã {c}
            </button>
          ))}
          <button className="btn-outline" onClick={() => download('da', examsApi.docxUrl(exam.id, 'dap-an'))} disabled={!!busy}>
            {busy === 'da' ? <Loader2 className="h-4 w-4 animate-spin" /> : <KeyRound className="h-4 w-4" />} Đáp án & HDG
          </button>
        </div>
        {!variantCodes.length && (
          <p className="mt-2 text-xs text-slate-500">Chưa trộn mã đề — file .zip lúc này chỉ gồm đề gốc và đáp án đề gốc.</p>
        )}
      </Section>

      {exam.variants.length > 0 && <AnswerKey exam={exam} />}
    </div>
  );
}

function AnswerKey({ exam }: { exam: ExamDetail }) {
  const parts = [1, 2, 3].filter((p) => exam.variants[0].items.some((it) => it.part === p));
  return (
    <Section title="Bảng đáp án các mã đề">
      <div className="space-y-4">
        {parts.map((p) => {
          const count = exam.variants[0].items.filter((it) => it.part === p).length;
          return (
            <div key={p}>
              <div className="mb-1.5 text-xs font-semibold text-slate-600 dark:text-slate-300">{PART_LABELS[p]}</div>
              <div className="overflow-x-auto">
                <table className="text-center text-xs">
                  <thead>
                    <tr className="bg-slate-50 dark:bg-white/5">
                      <th className="border border-slate-200 px-2 py-1 dark:border-ink-line">Mã \ Câu</th>
                      {Array.from({ length: count }, (_, i) => (
                        <th key={i} className="min-w-[2rem] border border-slate-200 px-1.5 py-1 dark:border-ink-line">
                          {ROMAN[p]}.{i + 1}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {exam.variants.map((v) => (
                      <tr key={v.code}>
                        <td className="border border-slate-200 px-2 py-1 font-semibold dark:border-ink-line">{v.code}</td>
                        {v.items
                          .filter((it) => it.part === p)
                          .map((it) => (
                            <td
                              key={it.number}
                              className="whitespace-nowrap border border-slate-200 px-1.5 py-1 font-mono dark:border-ink-line"
                            >
                              {it.answer}
                            </td>
                          ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          );
        })}
      </div>
    </Section>
  );
}

function Section({ title, right, children }: { title: string; right?: ReactNode; children: ReactNode }) {
  return (
    <section className="card p-4">
      <div className="mb-3 flex items-center justify-between gap-3">
        <h3 className="text-sm font-semibold text-slate-800 dark:text-slate-100">{title}</h3>
        {right}
      </div>
      {children}
    </section>
  );
}

function Field({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div>
      <label className="label">{label}</label>
      {children}
    </div>
  );
}

function Toggle({ checked, onChange, label, hint }: { checked: boolean; onChange: (v: boolean) => void; label: string; hint?: string }) {
  return (
    <label
      className={cn(
        'flex cursor-pointer items-start gap-2 rounded-lg border p-2.5 text-[13px] transition',
        checked
          ? 'border-brand-400 bg-brand-50/60 text-slate-800 dark:border-brand-400/60 dark:bg-brand-500/10 dark:text-slate-100'
          : 'border-slate-200 text-slate-600 dark:border-ink-line dark:text-slate-300',
      )}
    >
      <input type="checkbox" className="mt-0.5" checked={checked} onChange={(e) => onChange(e.target.checked)} />
      <span>
        {label}
        {hint && <span className="mt-0.5 block text-[11px] text-slate-400">{hint}</span>}
      </span>
    </label>
  );
}
