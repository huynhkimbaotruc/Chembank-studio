import type { NextSmartId, NodeInput, TreeNode, TreeResponse } from '../types';
import { json, request } from './client';

export const taxonomyApi = {
  tree: () => request<TreeResponse>('/api/taxonomy/tree'),
  create: (data: NodeInput) => request<TreeNode>('/api/taxonomy', { method: 'POST', ...json(data) }),
  update: (id: number, data: NodeInput) =>
    request<TreeNode>(`/api/taxonomy/${id}`, { method: 'PATCH', ...json(data) }),
  remove: (id: number, force = false) =>
    request<{ deleted_nodes: number; deleted_questions: number }>(
      `/api/taxonomy/${id}?force=${force}`,
      { method: 'DELETE' },
    ),
  reorder: (parent_id: number | null, ordered_ids: number[]) =>
    request<{ ok: boolean }>('/api/taxonomy/reorder', { method: 'POST', ...json({ parent_id, ordered_ids }) }),
  nextSmartId: (id: number) => request<NextSmartId>(`/api/taxonomy/${id}/next-smart-id`),
};
