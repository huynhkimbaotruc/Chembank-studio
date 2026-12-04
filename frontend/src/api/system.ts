import type { DataDirMode, DataDirResult, FolderInfo, HealthInfo, SystemInfo } from '../types';
import { json, request } from './client';

export const systemApi = {
  info: () => request<SystemInfo>('/api/system/info'),
  inspect: (path: string) => request<FolderInfo>('/api/system/inspect-folder', { method: 'POST', ...json({ path }) }),
  setDataDir: (path: string, mode: DataDirMode) =>
    request<DataDirResult>('/api/system/data-dir', { method: 'PUT', ...json({ path, mode }) }),
  pickFolder: (initial?: string | null) =>
    request<{ path: string | null }>('/api/system/pick-folder', { method: 'POST', ...json({ initial: initial ?? null }) }),
  restart: () => request<{ ok: boolean }>('/api/system/restart', { method: 'POST' }),
  health: () => request<HealthInfo>('/api/health'),
};

/** Khởi động lại máy chủ (launcher Desktop) rồi chờ tiến trình MỚI (pid khác) trả lời /api/health. */
export async function restartAndWait(timeoutMs = 90_000): Promise<HealthInfo> {
  const before = await systemApi.health().catch(() => null);
  await systemApi.restart();
  const end = Date.now() + timeoutMs;
  while (Date.now() < end) {
    await new Promise((r) => setTimeout(r, 700));
    try {
      const h = await systemApi.health();
      if (h.ready && (!before || h.pid !== before.pid)) return h;
    } catch {
      /* máy chủ đang khởi động lại */
    }
  }
  throw new Error('Máy chủ chưa khởi động lại kịp. Hãy đóng và mở lại ứng dụng.');
}
