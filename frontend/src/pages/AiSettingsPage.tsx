import { CheckCircle2, Eye, EyeOff, KeyRound, Loader2, PlugZap, Save, ShieldCheck, Sparkles, Trash2, XCircle } from 'lucide-react';
import { useEffect, useState } from 'react';
import { aiApi } from '../api/ai';
import { useToast } from '../context/ToastContext';
import { cn } from '../lib/utils';
import type { AiProvider, AiSettings, AiSettingsInput } from '../types';

const PROVIDERS: { key: AiProvider; name: string; vendor: string; keyLink: string; keyPrefix: string }[] = [
  { key: 'claude', name: 'Claude', vendor: 'Anthropic', keyLink: 'console.anthropic.com → API Keys', keyPrefix: 'sk-ant-…' },
  { key: 'gemini', name: 'Gemini', vendor: 'Google AI', keyLink: 'aistudio.google.com → Get API key', keyPrefix: 'AIza…' },
];

interface Draft {
  key: string;
  model: string;
}

export default function AiSettingsPage() {
  const { notify } = useToast();
  const [settings, setSettings] = useState<AiSettings | null>(null);
  const [provider, setProvider] = useState<AiProvider>('claude');
  const [drafts, setDrafts] = useState<Record<AiProvider, Draft>>({
    claude: { key: '', model: '' },
    gemini: { key: '', model: '' },
  });
  const [show, setShow] = useState<Record<AiProvider, boolean>>({ claude: false, gemini: false });
  const [busy, setBusy] = useState(false);
  const [testing, setTesting] = useState<AiProvider | null>(null);
  const [tests, setTests] = useState<Partial<Record<AiProvider, { ok: boolean; message: string }>>>({});

  const apply = (s: AiSettings) => {
    setSettings(s);
    setProvider(s.provider);
    setDrafts({ claude: { key: '', model: s.claude_model }, gemini: { key: '', model: s.gemini_model } });
  };

  useEffect(() => {
    aiApi.getSettings().then(apply).catch((e) => notify((e as Error).message, 'error'));
  }, [notify]);

  if (!settings) {
    return (
      <div className="flex h-full items-center justify-center">
        <Loader2 className="h-5 w-5 animate-spin text-slate-400" />
      </div>
    );
  }

  const keySet = (p: AiProvider) => (p === 'claude' ? settings.anthropic_key_set : settings.gemini_key_set);
  const keyHint = (p: AiProvider) => (p === 'claude' ? settings.anthropic_key_hint : settings.gemini_key_hint);
  const savedModel = (p: AiProvider) => (p === 'claude' ? settings.claude_model : settings.gemini_model);
  const dirty =
    provider !== settings.provider ||
    (['claude', 'gemini'] as const).some((p) => drafts[p].key.trim() || drafts[p].model.trim() !== savedModel(p));

  const payload = (): AiSettingsInput => {
    const out: AiSettingsInput = { provider };
    if (drafts.claude.key.trim()) out.anthropic_key = drafts.claude.key.trim();
    if (drafts.gemini.key.trim()) out.gemini_key = drafts.gemini.key.trim();
    if (drafts.claude.model.trim()) out.claude_model = drafts.claude.model.trim();
    if (drafts.gemini.model.trim()) out.gemini_model = drafts.gemini.model.trim();
    return out;
  };

  const save = async (silent = false) => {
    setBusy(true);
    try {
      const s = await aiApi.saveSettings(payload());
      apply(s);
      if (!silent) notify('Đã lưu cài đặt AI.');
      return true;
    } catch (e) {
      notify((e as Error).message, 'error');
      return false;
    } finally {
      setBusy(false);
    }
  };

  const removeKey = async (p: AiProvider) => {
    if (!window.confirm(`Xóa API key ${p === 'claude' ? 'Claude' : 'Gemini'} đã lưu trên máy này?`)) return;
    try {
      apply(await aiApi.saveSettings(p === 'claude' ? { anthropic_key: '' } : { gemini_key: '' }));
      setTests((t) => ({ ...t, [p]: undefined }));
      notify('Đã xóa API key.');
    } catch (e) {
      notify((e as Error).message, 'error');
    }
  };

  const test = async (p: AiProvider) => {
    if (dirty && !(await save(true))) return;
    setTesting(p);
    try {
      const r = await aiApi.test(p);
      setTests((t) => ({ ...t, [p]: r }));
    } catch (e) {
      setTests((t) => ({ ...t, [p]: { ok: false, message: (e as Error).message } }));
    } finally {
      setTesting(null);
    }
  };

  return (
    <div className="scroll-thin h-full overflow-y-auto">
      <div className="mx-auto max-w-3xl px-6 py-8">
        <div className="mb-6 flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-50 text-brand-700 dark:bg-brand-500/15 dark:text-brand-300">
            <Sparkles className="h-5 w-5" />
          </div>
          <div>
            <h1 className="text-xl font-semibold tracking-tight text-slate-900 dark:text-white">Cài đặt AI</h1>
            <p className="text-sm text-slate-500 dark:text-slate-400">
              API key và model dùng cho tính năng “Sinh câu tương tự (AI)” trên thẻ câu hỏi.
            </p>
          </div>
        </div>

        <section className="card mb-5 p-5">
          <div className="label">Nhà cung cấp mặc định</div>
          <div className="grid gap-2 sm:grid-cols-2">
            {PROVIDERS.map((p) => (
              <button
                key={p.key}
                type="button"
                onClick={() => setProvider(p.key)}
                className={cn(
                  'flex items-center gap-3 rounded-xl border px-4 py-3 text-left transition',
                  provider === p.key
                    ? 'border-brand-500 bg-brand-50/60 ring-1 ring-brand-500/40 dark:border-brand-400 dark:bg-brand-500/10'
                    : 'border-slate-200 hover:border-slate-300 dark:border-ink-line dark:hover:border-slate-500',
                )}
              >
                <span
                  className={cn(
                    'flex h-4 w-4 shrink-0 items-center justify-center rounded-full border-2',
                    provider === p.key ? 'border-brand-600 dark:border-brand-400' : 'border-slate-300 dark:border-slate-500',
                  )}
                >
                  {provider === p.key && <span className="h-1.5 w-1.5 rounded-full bg-brand-600 dark:bg-brand-400" />}
                </span>
                <span className="min-w-0 flex-1">
                  <span className="block text-sm font-semibold text-slate-900 dark:text-white">
                    {p.name} <span className="font-normal text-slate-500 dark:text-slate-400">({p.vendor})</span>
                  </span>
                  <span className="block truncate font-mono text-xs text-slate-500 dark:text-slate-400">
                    {savedModel(p.key)}
                  </span>
                </span>
                {keySet(p.key) ? (
                  <span className="badge bg-emerald-50 text-emerald-700 dark:bg-emerald-500/15 dark:text-emerald-300">Có key</span>
                ) : (
                  <span className="badge bg-slate-100 text-slate-500 dark:bg-white/5 dark:text-slate-400">Chưa có key</span>
                )}
              </button>
            ))}
          </div>
        </section>

        {PROVIDERS.map((p) => {
          const d = drafts[p.key];
          const t = tests[p.key];
          const models = p.key === 'claude' ? settings.claude_models : settings.gemini_models;
          return (
            <section key={p.key} className="card mb-5 p-5">
              <div className="mb-4 flex items-center gap-2">
                <KeyRound className="h-4 w-4 text-brand-600 dark:text-brand-300" />
                <h2 className="text-[15px] font-semibold text-slate-900 dark:text-white">
                  {p.name} ({p.vendor})
                </h2>
                <span className="ml-auto text-[11px] text-slate-400">Lấy key: {p.keyLink}</span>
              </div>

              <div className="grid gap-4 sm:grid-cols-[1fr_240px]">
                <div>
                  <label className="label" htmlFor={`key-${p.key}`}>
                    API key
                  </label>
                  <div className="flex gap-2">
                    <div className="relative flex-1">
                      <input
                        id={`key-${p.key}`}
                        className="input pr-9 font-mono"
                        type={show[p.key] ? 'text' : 'password'}
                        autoComplete="off"
                        spellCheck={false}
                        value={d.key}
                        onChange={(e) => setDrafts((cur) => ({ ...cur, [p.key]: { ...cur[p.key], key: e.target.value } }))}
                        placeholder={keySet(p.key) ? `Đã lưu ${keyHint(p.key)} — nhập key mới để thay` : p.keyPrefix}
                      />
                      <button
                        type="button"
                        className="icon-btn absolute right-1 top-1/2 -translate-y-1/2"
                        onClick={() => setShow((s) => ({ ...s, [p.key]: !s[p.key] }))}
                        title={show[p.key] ? 'Ẩn ký tự' : 'Hiện ký tự đang gõ'}
                      >
                        {show[p.key] ? <EyeOff className="h-3.5 w-3.5" /> : <Eye className="h-3.5 w-3.5" />}
                      </button>
                    </div>
                    {keySet(p.key) && (
                      <button className="btn-outline text-xs hover:!border-rose-400 hover:!text-rose-600" onClick={() => removeKey(p.key)} title="Xóa key đã lưu">
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    )}
                  </div>
                </div>
                <div>
                  <label className="label" htmlFor={`model-${p.key}`}>
                    Model
                  </label>
                  <input
                    id={`model-${p.key}`}
                    className="input font-mono"
                    list={`models-${p.key}`}
                    value={d.model}
                    onChange={(e) => setDrafts((cur) => ({ ...cur, [p.key]: { ...cur[p.key], model: e.target.value } }))}
                  />
                  <datalist id={`models-${p.key}`}>
                    {models.map((m) => (
                      <option key={m} value={m} />
                    ))}
                  </datalist>
                </div>
              </div>

              <div className="mt-3 flex flex-wrap items-center gap-3">
                <button className="btn-outline text-xs" onClick={() => test(p.key)} disabled={testing != null || (!keySet(p.key) && !d.key.trim())}>
                  {testing === p.key ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <PlugZap className="h-3.5 w-3.5" />}
                  Kiểm tra kết nối
                </button>
                {t && (
                  <span
                    className={cn(
                      'inline-flex items-center gap-1.5 text-xs',
                      t.ok ? 'text-emerald-600 dark:text-emerald-300' : 'text-rose-600 dark:text-rose-300',
                    )}
                  >
                    {t.ok ? <CheckCircle2 className="h-3.5 w-3.5" /> : <XCircle className="h-3.5 w-3.5" />}
                    {t.message}
                  </span>
                )}
              </div>
            </section>
          );
        })}

        <div className="mb-6 flex justify-end">
          <button className="btn-primary" onClick={() => save()} disabled={busy || !dirty}>
            {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
            Lưu cài đặt
          </button>
        </div>

        <div className="flex gap-3 rounded-xl border border-amber-200 bg-amber-50/70 p-4 text-sm text-amber-900 dark:border-amber-500/30 dark:bg-amber-500/10 dark:text-amber-200">
          <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0" />
          <div className="space-y-1">
            <p>
              Key được lưu <b>cục bộ</b> trong <code className="font-mono text-xs">data/chembank.db</code> và chỉ gửi tới máy chủ của nhà cung cấp
              tương ứng khi bạn sinh câu hỏi. Giao diện chỉ hiển thị 4 ký tự cuối, không bao giờ hiện lại key đầy đủ.
            </p>
            <p>
              Key <b>không được mã hóa</b> trong file CSDL. Nếu thư mục dự án đồng bộ qua OneDrive, file này cũng nằm trên OneDrive: không chia sẻ
              thư mục <code className="font-mono text-xs">data/</code> cho người khác. Nên đặt giới hạn chi tiêu (spend limit) cho key trên trang
              quản lý của nhà cung cấp.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
