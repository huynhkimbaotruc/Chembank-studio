import { AlertTriangle } from 'lucide-react';
import { useEffect, useState } from 'react';
import { systemApi } from './api/system';
import Header, { type PageKey } from './components/layout/Header';
import FirstRunModal from './components/system/FirstRunModal';
import AdminPage from './pages/AdminPage';
import AiSettingsPage from './pages/AiSettingsPage';
import ExamsPage from './pages/ExamsPage';
import ImportPage from './pages/ImportPage';
import SystemSettingsPage from './pages/SystemSettingsPage';
import WorkspacePage from './pages/WorkspacePage';
import type { SystemInfo } from './types';

export default function App() {
  const [page, setPage] = useState<PageKey>('workspace');
  const [sys, setSys] = useState<SystemInfo | null>(null);
  const [setupDone, setSetupDone] = useState(false);

  useEffect(() => {
    systemApi.info().then(setSys).catch(() => undefined);
  }, []);

  return (
    <div className="flex h-full flex-col">
      <Header page={page} onNavigate={setPage} />
      {sys?.data_dir_warning && page !== 'system' && (
        <button
          onClick={() => setPage('system')}
          className="flex shrink-0 items-center gap-2 border-b border-amber-300 bg-amber-50 px-4 py-2 text-left text-sm text-amber-900 dark:border-amber-500/40 dark:bg-amber-500/10 dark:text-amber-200"
        >
          <AlertTriangle className="h-4 w-4 shrink-0" />
          <span className="min-w-0 flex-1 truncate">{sys.data_dir_warning}</span>
          <span className="shrink-0 font-medium underline">Mở Cài đặt hệ thống</span>
        </button>
      )}
      <main className="min-h-0 flex-1">
        {page === 'workspace' && <WorkspacePage onOpenAiSettings={() => setPage('ai-settings')} />}
        {page === 'import' && <ImportPage onOpenWorkspace={() => setPage('workspace')} />}
        {page === 'exams' && <ExamsPage onOpenWorkspace={() => setPage('workspace')} />}
        {page === 'admin' && <AdminPage />}
        {page === 'ai-settings' && <AiSettingsPage />}
        {page === 'system' && <SystemSettingsPage />}
      </main>
      {sys?.needs_setup && !setupDone && <FirstRunModal info={sys} onDone={() => setSetupDone(true)} />}
    </div>
  );
}
