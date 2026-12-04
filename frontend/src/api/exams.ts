import type { ExamDetail, ExamSettings, ExamSummary, MatrixResult, MatrixRow, Question } from '../types';
import { json, request } from './client';

export const examsApi = {
  list: () => request<ExamSummary[]>('/api/exams'),
  get: (id: number) => request<ExamDetail>(`/api/exams/${id}`),
  create: (title: string, description: string, question_ids: number[]) =>
    request<ExamDetail>('/api/exams', { method: 'POST', ...json({ title, description, question_ids }) }),
  remove: (id: number) => request<{ ok: boolean }>(`/api/exams/${id}`, { method: 'DELETE' }),
  exportText: (id: number, withAnswer: boolean) =>
    request<string>(`/api/exams/${id}/export.txt?with_answer=${withAnswer}`),

  // ---- Giai đoạn 3
  saveSettings: (id: number, settings: ExamSettings) =>
    request<ExamDetail>(`/api/exams/${id}/settings`, { method: 'PUT', ...json(settings) }),
  shuffle: (id: number, settings: ExamSettings, seed?: number) =>
    request<ExamDetail>(`/api/exams/${id}/shuffle`, { method: 'POST', ...json({ settings, seed }) }),
  /** code: mã đề | 'goc' | 'dap-an' */
  docxUrl: (id: number, code: string) => `/api/exams/${id}/export.docx?code=${encodeURIComponent(code)}`,
  zipUrl: (id: number) => `/api/exams/${id}/export.zip`,

  matrixAvailability: (rows: MatrixRow[], exclude_ids: number[]) =>
    request<{ available: number[] }>('/api/exams/matrix/availability', {
      method: 'POST',
      ...json({ rows, exclude_ids }),
    }),
  matrixGenerate: (rows: MatrixRow[], prefer_least_used: boolean, exclude_ids: number[]) =>
    request<MatrixResult>('/api/exams/matrix/generate', {
      method: 'POST',
      ...json({ rows, prefer_least_used, exclude_ids }),
    }),
  swap: (question_id: number, exclude_ids: number[], prefer_least_used: boolean) =>
    request<Question>('/api/exams/swap', { method: 'POST', ...json({ question_id, exclude_ids, prefer_least_used }) }),
};

/** Tải file qua URL của backend; báo lỗi nếu máy chủ trả lỗi (VD chưa trộn mã đề). */
export async function downloadFile(url: string): Promise<void> {
  const res = await fetch(url);
  if (!res.ok) {
    let msg = `Lỗi ${res.status}`;
    try {
      const d = (await res.json()).detail;
      if (typeof d === 'string') msg = d;
    } catch {
      /* ignore */
    }
    throw new Error(msg);
  }
  const blob = await res.blob();
  const disp = res.headers.get('content-disposition') ?? '';
  const m = /filename\*=UTF-8''([^;]+)/i.exec(disp) ?? /filename="?([^";]+)"?/i.exec(disp);
  const name = m ? decodeURIComponent(m[1]) : 'download';
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = name;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 4000);
}
