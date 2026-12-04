// Cầu nối an toàn (contextIsolation) giữa giao diện React và vỏ Electron.
// Giao diện kiểm tra `window.chembankDesktop` để dùng hộp thoại gốc của hệ điều hành.
const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('chembankDesktop', {
  isDesktop: true,
  platform: process.platform,
  /** Hộp thoại chọn thư mục của HĐH, gắn với cửa sổ ứng dụng. Trả về đường dẫn hoặc null nếu hủy. */
  pickFolder: (initial) => ipcRenderer.invoke('chembank:pick-folder', initial ?? null),
  /** Mở một thư mục/file bằng Explorer / Finder. */
  openPath: (p) => ipcRenderer.invoke('chembank:open-path', p),
  appVersion: () => ipcRenderer.invoke('chembank:version'),
});
