import { FileStack, FileUp, FlaskConical, Gauge, LayoutGrid, Moon, Settings2, Sparkles, Sun } from 'lucide-react';
import { useCart } from '../../context/CartContext';
import { useTheme } from '../../context/ThemeContext';
import { cn } from '../../lib/utils';

export type PageKey = 'workspace' | 'import' | 'exams' | 'admin' | 'ai-settings' | 'system';

interface Props {
  page: PageKey;
  onNavigate: (p: PageKey) => void;
}

export default function Header({ page, onNavigate }: Props) {
  const { theme, toggle } = useTheme();
  const { items } = useCart();

  const tab = (key: PageKey, label: string, Icon: typeof LayoutGrid, extra?: number) => (
    <button
      onClick={() => onNavigate(key)}
      className={cn(
        'inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-sm font-medium transition',
        page === key
          ? 'bg-slate-900/[0.06] text-slate-900 dark:bg-white/10 dark:text-white'
          : 'text-slate-500 hover:text-slate-800 dark:text-slate-400 dark:hover:text-slate-100',
      )}
    >
      <Icon className="h-4 w-4" />
      {label}
      {extra ? (
        <span className="ml-0.5 rounded-full bg-brand-600 px-1.5 text-[10px] font-semibold leading-4 text-white">
          {extra}
        </span>
      ) : null}
    </button>
  );

  return (
    <header className="flex h-14 shrink-0 items-center justify-between border-b border-slate-200/80 bg-white/80 px-4 backdrop-blur dark:border-ink-line/60 dark:bg-ink/80">
      <div className="flex items-center gap-6">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-brand-500 to-brand-700 text-white shadow-soft">
            <FlaskConical className="h-[18px] w-[18px]" />
          </div>
          <div className="leading-tight">
            <div className="text-[15px] font-semibold tracking-tight text-slate-900 dark:text-white">ChemBank Studio</div>
            <div className="text-[11px] text-slate-500 dark:text-slate-400">Ngân hàng câu hỏi Hóa học THPT</div>
          </div>
        </div>
        <nav className="flex items-center gap-1">
          {tab('workspace', 'Workspace', LayoutGrid, items.length)}
          {tab('import', 'Import Word/JSON', FileUp)}
          {tab('exams', 'Đề thi đã lưu', FileStack)}
          {tab('admin', 'Quản trị', Gauge)}
          {tab('ai-settings', 'Cài đặt AI', Sparkles)}
        </nav>
      </div>
      <div className="flex items-center gap-2">
        <button
          onClick={() => onNavigate('system')}
          className={cn('btn-outline h-9 w-9 !px-0', page === 'system' && 'bg-slate-900/[0.06] dark:bg-white/10')}
          title="Cài đặt hệ thống (thư mục dữ liệu)"
        >
          <Settings2 className="h-4 w-4" />
        </button>
        <button
          onClick={toggle}
          className="btn-outline h-9 w-9 !px-0"
          title={theme === 'dark' ? 'Chuyển sang Light Mode' : 'Chuyển sang Dark Mode'}
        >
          {theme === 'dark' ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
        </button>
      </div>
    </header>
  );
}
