import { request } from './client';

export const imagesApi = {
  upload: (file: File) => {
    const form = new FormData();
    form.append('file', file);
    return request<{ filename: string; url: string; warning: string | null }>('/api/images', { method: 'POST', body: form });
  },
  url: (filename: string) => `/images/${encodeURIComponent(filename)}`,
};
