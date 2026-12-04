import { useState } from 'react';
import Header, { type PageKey } from './components/layout/Header';
import AdminPage from './pages/AdminPage';
import AiSettingsPage from './pages/AiSettingsPage';
import ExamsPage from './pages/ExamsPage';
import ImportPage from './pages/ImportPage';
import WorkspacePage from './pages/WorkspacePage';

export default function App() {
  const [page, setPage] = useState<PageKey>('workspace');

  return (
    <div className="flex h-full flex-col">
      <Header page={page} onNavigate={setPage} />
      <main className="min-h-0 flex-1">
        {page === 'workspace' && <WorkspacePage onOpenAiSettings={() => setPage('ai-settings')} />}
        {page === 'import' && <ImportPage onOpenWorkspace={() => setPage('workspace')} />}
        {page === 'exams' && <ExamsPage onOpenWorkspace={() => setPage('workspace')} />}
        {page === 'admin' && <AdminPage />}
        {page === 'ai-settings' && <AiSettingsPage />}
      </main>
    </div>
  );
}
