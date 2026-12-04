import { Archive, BarChart3, DatabaseBackup, Gauge, Loader2, RefreshCw } from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';
import { adminApi } from '../api/admin';
import { taxonomyApi } from '../api/taxonomy';
import ArchiveSection from '../components/admin/ArchiveSection';
import ExportSection from '../components/admin/ExportSection';
import OptimizeSection from '../components/admin/OptimizeSection';
import StatsSection from '../components/admin/StatsSection';
import { useToast } from '../context/ToastContext';
import { cn } from '../lib/utils';
import type { AdminStats, TreeNode } from '../types';

type Tab = 'stats' | 'optimize' | 'archive' | 'export';

const TABS: { key: Tab; label: string; icon: typeof Gauge }[] = [
  { key: 'stats', label: 'Thống kê', icon: BarChart3 },
  { key: 'optimize', label: 'Tối ưu 1-click', icon: Gauge },
  { key: 'archive', label: 'Lưu trữ phân tách', icon: Archive },
  { key: 'export', label: 'Xuất & Sao lưu', icon: DatabaseBackup },
];

export default function AdminPage() {
  const { notify } = useToast();
  const [tab, setTab] = useState<Tab>('stats');
  const [stats, setStats] = useState<AdminStats | null>(null);
  const [tree, setTree] = useState<TreeNode[]>([]);
  const [loading, setLoading] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [s, t] = await Promise.all([adminApi.stats(), taxonomyApi.tree()]);
      setStats(s);
      setTree(t.nodes);
    } catch (e) {
      notify((e as Error).message, 'error');
    } finally {
      setLoading(false);
    }
  }, [notify]);

  useEffect(() => {
    load();
  }, [load]);

  return (
    <div className="scroll-thin h-full overflow-y-auto">
      <div className="mx-auto max-w-7xl px-6 py-6">
        <div className="mb-5 flex flex-wrap items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-50 text-brand-700 dark:bg-brand-500/15 dark:text-brand-300">
            <Gauge className="h-5 w-5" />
          </div>
          <div className="mr-auto">
            <h1 className="text-xl font-semibold tracking-tight text-slate-900 dark:text-white">Quản trị & Tối ưu dữ liệu</h1>
            <p className="text-sm text-slate-500 dark:text-slate-400">
              Sức khỏe kho câu hỏi, dọn dẹp, lưu trữ, xuất bản và sao lưu.
              {stats && <span className="ml-1 text-xs text-slate-400">Cập nhật {new Date(stats.generated_at).toLocaleTimeString('vi-VN')}</span>}
            </p>
          </div>
          <button className="btn-outline" onClick={load} disabled={loading}>
            <RefreshCw className={cn('h-4 w-4', loading && 'animate-spin')} /> Làm mới
          </button>
        </div>

        <nav className="mb-5 flex flex-wrap gap-1 border-b border-slate-200 dark:border-ink-line" role="tablist">
          {TABS.map((t) => (
            <button
              key={t.key}
              role="tab"
              aria-selected={tab === t.key}
              onClick={() => setTab(t.key)}
              className={cn(
                '-mb-px inline-flex items-center gap-1.5 border-b-2 px-3 py-2 text-sm font-medium transition',
                tab === t.key
                  ? 'border-brand-600 text-brand-700 dark:border-brand-400 dark:text-brand-200'
                  : 'border-transparent text-slate-500 hover:text-slate-800 dark:text-slate-400 dark:hover:text-slate-100',
              )}
            >
              <t.icon className="h-4 w-4" />
              {t.label}
            </button>
          ))}
        </nav>

        {!stats ? (
          <div className="flex h-60 items-center justify-center">
            <Loader2 className="h-5 w-5 animate-spin text-slate-400" />
          </div>
        ) : (
          <>
            {tab === 'stats' && <StatsSection stats={stats} />}
            {tab === 'optimize' && <OptimizeSection stats={stats} onChanged={load} />}
            {tab === 'archive' && <ArchiveSection stats={stats} tree={tree} onChanged={load} />}
            {tab === 'export' && <ExportSection stats={stats} tree={tree} />}
          </>
        )}
      </div>
    </div>
  );
}
