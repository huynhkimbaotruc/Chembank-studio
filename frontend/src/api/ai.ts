import type { AiProvider, AiSettings, AiSettingsInput, GenerateSimilarInput, GenerateSimilarResult } from '../types';
import { json, request } from './client';

export const aiApi = {
  getSettings: () => request<AiSettings>('/api/ai/settings'),
  saveSettings: (data: AiSettingsInput) => request<AiSettings>('/api/ai/settings', { method: 'PUT', ...json(data) }),
  test: (provider: AiProvider) =>
    request<{ ok: boolean; message: string }>('/api/ai/test', { method: 'POST', ...json({ provider }) }),
  generateSimilar: (data: GenerateSimilarInput) =>
    request<GenerateSimilarResult>('/api/ai/generate-similar', { method: 'POST', ...json(data) }),
};
