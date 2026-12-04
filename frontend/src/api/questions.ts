import type {
  QuestionDetail,
  QuestionFilters,
  QuestionInput,
  QuestionPage,
  ResolveIdsResult,
} from '../types';
import { json, request } from './client';

export interface ListParams extends QuestionFilters {
  node_id: number | null;
  page: number;
  page_size: number;
}

function toQuery(p: ListParams): string {
  const s = new URLSearchParams();
  if (p.q.trim()) s.set('q', p.q.trim());
  if (p.node_id != null) s.set('node_id', String(p.node_id));
  p.levels.forEach((v) => s.append('levels', v));
  p.qtypes.forEach((v) => s.append('qtypes', v));
  p.categories.forEach((v) => s.append('categories', v));
  if (p.usage) s.set('usage', p.usage);
  s.set('sort', p.sort);
  s.set('page', String(p.page));
  s.set('page_size', String(p.page_size));
  return s.toString();
}

export const questionsApi = {
  list: (p: ListParams) => request<QuestionPage>(`/api/questions?${toQuery(p)}`),
  get: (id: number) => request<QuestionDetail>(`/api/questions/${id}`),
  create: (data: QuestionInput) =>
    request<QuestionDetail>('/api/questions', { method: 'POST', ...json(data) }),
  update: (id: number, data: QuestionInput) =>
    request<QuestionDetail>(`/api/questions/${id}`, { method: 'PUT', ...json(data) }),
  remove: (id: number) => request<{ ok: boolean }>(`/api/questions/${id}`, { method: 'DELETE' }),
  resolveIds: (text: string) =>
    request<ResolveIdsResult>('/api/questions/resolve-ids', { method: 'POST', ...json({ text }) }),
};
