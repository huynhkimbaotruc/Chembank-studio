// Cầu nối tới vỏ Electron (desktop/app/preload.js). Không có khi chạy trong trình duyệt thường.
export interface ChembankDesktop {
  isDesktop: true;
  platform: string;
  pickFolder: (initial?: string | null) => Promise<string | null>;
  openPath: (path: string) => Promise<string>;
  appVersion: () => Promise<string>;
}

declare global {
  interface Window {
    chembankDesktop?: ChembankDesktop;
  }
}

export const desktop: ChembankDesktop | undefined = typeof window !== 'undefined' ? window.chembankDesktop : undefined;
