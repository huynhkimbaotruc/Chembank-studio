import type {
  AdminStats,
  ArchiveCreateResult,
  ArchiveImportResult,
  ArchiveInfo,
  ArchivePreview,
  AutoBackup,
  DbOptimizeResult,
  ImageOptimizeResult,
  Job,
  OrphanScan,
  RestoreResult,
} from '../types';
import { json, request } from './client';

const upload = (file: File): RequestInit => {
  const fd = new FormData();
  fd.append('file', file);
  return { method: 'POST', body: fd };
};

export const adminApi = {
  stats: () => request<AdminStats>('/api/admin/stats'),
  job: <R>(id: string) => request<Job<R>>(`/api/admin/jobs/${id}`),

  optimizeImages: (dry_run: boolean, max_width: number) =>
    request<Job<ImageOptimizeResult>>('/api/admin/images/optimize', { method: 'POST', ...json({ dry_run, max_width }) }),
  orphans: () => request<OrphanScan>('/api/admin/images/orphans'),
  deleteOrphans: (names: string[]) =>
    request<{ moved: number; skipped: string[]; size: number }>('/api/admin/images/orphans/delete', {
      method: 'POST',
      ...json({ names }),
    }),
  restoreTrash: () => request<{ restored: number; kept_in_trash: number }>('/api/admin/trash/restore', { method: 'POST' }),
  emptyTrash: () => request<{ deleted: number; size: number }>('/api/admin/trash/empty', { method: 'POST' }),
  optimizeDb: () => request<Job<DbOptimizeResult>>('/api/admin/db/optimize', { method: 'POST' }),

  xlsxUrl: (nodeIds: number[]) =>
    '/api/admin/export.xlsx' + (nodeIds.length ? '?' + nodeIds.map((id) => `node_ids=${id}`).join('&') : ''),
  bookUrl: (nodeId: number, withIds: boolean) => `/api/admin/export-book.docx?node_id=${nodeId}&with_ids=${withIds}`,

  backupUrl: '/api/admin/backup',
  restore: (file: File) => request<RestoreResult>('/api/admin/restore', upload(file)),
  autoBackups: () => request<AutoBackup[]>('/api/admin/backups'),
  autoBackupUrl: (name: string) => `/api/admin/backups/${encodeURIComponent(name)}`,

  archives: () => request<ArchiveInfo[]>('/api/admin/archives'),
  archivePreview: (nodeId: number | null, schoolYear: string | null) => {
    const p = new URLSearchParams();
    if (nodeId != null) p.set('node_id', String(nodeId));
    if (schoolYear) p.set('school_year', schoolYear);
    return request<ArchivePreview>(`/api/admin/archives/preview?${p}`);
  },
  createArchive: (body: { node_id: number | null; school_year: string | null; remove: boolean; keep_used: boolean }) =>
    request<ArchiveCreateResult>('/api/admin/archives', { method: 'POST', ...json(body) }),
  archiveUrl: (name: string) => `/api/admin/archives/${encodeURIComponent(name)}`,
  restoreArchive: (name: string) =>
    request<ArchiveImportResult>(`/api/admin/archives/${encodeURIComponent(name)}/restore`, { method: 'POST' }),
  importArchive: (file: File) => request<ArchiveImportResult>('/api/admin/archives/import', upload(file)),
  deleteArchive: (name: string) =>
    request<{ ok: boolean }>(`/api/admin/archives/${encodeURIComponent(name)}`, { method: 'DELETE' }),
};

/** Chờ tác vụ nền xong, gọi onProgress mỗi lần hỏi. */
export async function waitJob<R>(job: Job<R>, onProgress: (j: Job<R>) => void): Promise<R> {
  let j = job;
  onProgress(j);
  while (j.status === 'running') {
    await new Promise((r) => setTimeout(r, 600));
    j = await adminApi.job<R>(j.id);
    onProgress(j);
  }
  if (j.status === 'error') throw new Error(j.error ?? 'Tác vụ thất bại');
  return j.result;
}

/** Tải file lớn bằng thẻ <a> (trình duyệt tự tải dạng luồng, không giữ cả file trong bộ nhớ). */
export function downloadDirect(url: string): void {
  const a = document.createElement('a');
  a.href = url;
  a.download = '';
  document.body.appendChild(a);
  a.click();
  a.remove();
}

export function formatBytes(n: number): string {
  if (n < 1024) return `${n} B`;
  const units = ['KB', 'MB', 'GB'];
  let v = n / 1024;
  let i = 0;
  while (v >= 1024 && i < units.length - 1) {
    v /= 1024;
    i++;
  }
  return `${v.toLocaleString('vi-VN', { maximumFractionDigits: v < 10 ? 1 : 0 })} ${units[i]}`;
}
