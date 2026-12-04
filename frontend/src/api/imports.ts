import type { CommitItem, CommitResult, ParseResult } from '../types';
import { json, request } from './client';

export const importsApi = {
  parse: (file: File) => {
    const form = new FormData();
    form.append('file', file);
    return request<ParseResult>('/api/import/parse', { method: 'POST', body: form });
  },
  commit: (items: CommitItem[]) => request<CommitResult>('/api/import/commit', { method: 'POST', ...json({ items }) }),
  samples: () => request<string[]>('/api/import/samples'),
  sampleUrl: (name: string) => `/api/import/samples/${encodeURIComponent(name)}`,
  /** Tải file mẫu về dạng File để parse ngay (nút "Dùng thử file mẫu"). */
  fetchSample: async (name: string): Promise<File> => {
    const res = await fetch(`/api/import/samples/${encodeURIComponent(name)}`);
    if (!res.ok) throw new Error('Không tải được file mẫu.');
    return new File([await res.blob()], name);
  },
};
