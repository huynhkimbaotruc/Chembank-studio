// Vỏ Desktop của ChemBank Studio (Electron).
//
// Luồng: màn hình chờ → chạy ngầm chembank_backend (FastAPI phục vụ cả API lẫn giao diện) trên cổng
// 8000 hoặc cổng trống → chờ GET /api/health sẵn sàng → mở cửa sổ chính (phóng to) → tắt cửa sổ thì tắt sạch backend.
// Backend thoát mã 3 = yêu cầu khởi động lại (đổi thư mục dữ liệu) → chạy lại trên CÙNG cổng; giao diện tự tải lại.
'use strict';

const { app, BrowserWindow, Menu, dialog, ipcMain, shell, session } = require('electron');
const { spawn, execFile } = require('node:child_process');
const fs = require('node:fs');
const net = require('node:net');
const os = require('node:os');
const path = require('node:path');

const HOST = '127.0.0.1';
const PREFERRED_PORT = 8000;
const RESTART_CODE = 3;
const HEALTH_TIMEOUT_MS = 120_000;
const TITLE = 'ChemBank Studio';
const ICON = path.join(__dirname, 'assets', 'icon.png');
const IS_MAC = process.platform === 'darwin';

let splash = null;
let mainWindow = null;
let backend = null; // ChildProcess
let port = null;
let quitting = false;
let backendLog = [];

// ------------------------------------------------------------------ đường dẫn
function configDir() {
  // trùng với backend/app_paths.config_dir()
  if (process.env.CHEMBANK_CONFIG_DIR) return process.env.CHEMBANK_CONFIG_DIR;
  if (process.platform === 'win32') return path.join(process.env.APPDATA || path.join(os.homedir(), 'AppData', 'Roaming'), 'ChemBankStudio');
  if (IS_MAC) return path.join(os.homedir(), 'Library', 'Application Support', 'ChemBankStudio');
  return path.join(process.env.XDG_CONFIG_HOME || path.join(os.homedir(), '.config'), 'ChemBankStudio');
}
const logDir = () => path.join(configDir(), 'logs');

/** Lệnh chạy backend: bản đóng gói dùng resources/backend; khi phát triển dùng bản PyInstaller trong build/ hoặc Python. */
function backendCommand(p) {
  const args = ['--port', String(p), '--parent-pid', String(process.pid)];
  const exe = process.platform === 'win32' ? 'chembank_backend.exe' : 'chembank_backend';
  if (app.isPackaged) return { cmd: path.join(process.resourcesPath, 'backend', exe), args, cwd: path.join(process.resourcesPath, 'backend') };
  const repo = path.resolve(__dirname, '..', '..');
  const built = path.join(repo, 'build', 'backend', 'chembank_backend', exe);
  if (!process.env.CHEMBANK_PYTHON && fs.existsSync(built)) return { cmd: built, args, cwd: path.dirname(built) };
  return { cmd: process.env.CHEMBANK_PYTHON || 'python', args: [path.join(repo, 'chembank_backend.py'), ...args], cwd: repo };
}

// ------------------------------------------------------------------ cổng + health
function portFree(p) {
  return new Promise((resolve) => {
    const srv = net.createServer();
    srv.once('error', () => resolve(false));
    srv.listen(p, HOST, () => srv.close(() => resolve(true)));
  });
}
async function findPort(preferred) {
  if (await portFree(preferred)) return preferred;
  return new Promise((resolve, reject) => {
    const srv = net.createServer();
    srv.once('error', reject);
    srv.listen(0, HOST, () => {
      const p = srv.address().port;
      srv.close(() => resolve(p));
    });
  });
}
async function health(timeoutMs = 1500) {
  try {
    const r = await fetch(`http://${HOST}:${port}/api/health`, { signal: AbortSignal.timeout(timeoutMs) });
    const h = await r.json();
    return h && h.app === 'chembank-studio' && h.ready ? h : null;
  } catch {
    return null;
  }
}
async function waitHealthy(child) {
  const end = Date.now() + HEALTH_TIMEOUT_MS;
  while (Date.now() < end) {
    if (child.exitCode !== null || child.signalCode !== null) return null;
    const h = await health(800);
    if (h && h.pid === child.pid) return h;
    await new Promise((r) => setTimeout(r, 250));
  }
  return null;
}

// ------------------------------------------------------------------ tiến trình backend
function startBackend() {
  const { cmd, args, cwd } = backendCommand(port);
  backendLog = [];
  const child = spawn(cmd, args, {
    cwd,
    env: { ...process.env, CHEMBANK_DESKTOP: '1', PYTHONUTF8: '1', PYTHONIOENCODING: 'utf-8' },
    windowsHide: true,
    stdio: ['ignore', 'pipe', 'pipe'],
  });
  const keep = (buf) => {
    backendLog.push(buf.toString('utf8'));
    if (backendLog.length > 200) backendLog.shift();
  };
  child.stdout?.on('data', keep);
  child.stderr?.on('data', keep);
  child.on('error', (err) => keep(Buffer.from(String(err))));
  child.on('exit', (code, signal) => onBackendExit(child, code, signal));
  backend = child;
  return child;
}

async function onBackendExit(child, code, signal) {
  if (child !== backend) return;
  backend = null;
  if (quitting) return;
  if (code === RESTART_CODE) {
    // đổi thư mục dữ liệu… => chạy lại trên cùng cổng; giao diện (restartAndWait) tự tải lại khi health có pid mới
    const next = startBackend();
    if (!(await waitHealthy(next))) await fatal('Không khởi động lại được máy chủ ChemBank.');
    return;
  }
  if (code === 0 && !signal) {
    app.quit(); // POST /api/system/shutdown
    return;
  }
  const choice = await dialog.showMessageBox(mainWindow ?? undefined, {
    type: 'error',
    title: TITLE,
    message: 'Máy chủ ChemBank dừng bất ngờ.',
    detail: `Mã thoát: ${code ?? signal}.\nNhật ký: ${path.join(logDir(), 'chembank.log')}`,
    buttons: ['Khởi động lại', 'Mở thư mục nhật ký', 'Thoát'],
    defaultId: 0,
    cancelId: 2,
  });
  if (choice.response === 0) {
    const next = startBackend();
    if (await waitHealthy(next)) mainWindow?.reload();
    else await fatal('Không khởi động lại được máy chủ ChemBank.');
  } else {
    if (choice.response === 1) await shell.openPath(logDir());
    app.quit();
  }
}

/** Tắt sạch backend: yêu cầu tắt êm → chờ ≤ 4 s → buộc dừng cả cây tiến trình. */
async function stopBackend() {
  const child = backend;
  if (!child || child.exitCode !== null) return;
  const exited = new Promise((r) => child.once('exit', r));
  try {
    await fetch(`http://${HOST}:${port}/api/system/shutdown`, { method: 'POST', signal: AbortSignal.timeout(1500) });
  } catch {
    /* máy chủ không trả lời: buộc dừng bên dưới */
  }
  const done = await Promise.race([exited.then(() => true), new Promise((r) => setTimeout(() => r(false), 4000))]);
  if (done) return;
  if (process.platform === 'win32') {
    await new Promise((r) => execFile('taskkill', ['/pid', String(child.pid), '/T', '/F'], { windowsHide: true }, () => r()));
  } else {
    child.kill('SIGKILL');
  }
}

// ------------------------------------------------------------------ cửa sổ
function createSplash() {
  splash = new BrowserWindow({
    width: 520,
    height: 340,
    frame: false,
    transparent: true,
    resizable: false,
    movable: true,
    show: false,
    center: true,
    skipTaskbar: false,
    alwaysOnTop: false,
    title: TITLE,
    icon: ICON,
    webPreferences: { contextIsolation: true, sandbox: true },
  });
  splash.loadFile(path.join(__dirname, 'splash.html'), { query: { v: app.getVersion() } });
  splash.once('ready-to-show', () => splash?.show());
  splash.on('closed', () => {
    splash = null;
  });
}
function splashStatus(text, isError = false) {
  splash?.webContents.executeJavaScript(`window.setStatus && window.setStatus(${JSON.stringify(text)}, ${isError})`).catch(() => {});
}

function createMainWindow(url) {
  mainWindow = new BrowserWindow({
    width: 1440,
    height: 900,
    minWidth: 900, // vừa màn hình laptop 1366×768 đặt tỉ lệ 125 %
    minHeight: 520,
    show: false,
    title: TITLE,
    icon: ICON,
    backgroundColor: '#FAF9F6',
    autoHideMenuBar: false,
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
      spellcheck: false,
    },
  });
  const origin = new URL(url).origin;
  mainWindow.on('page-title-updated', (e) => e.preventDefault());
  mainWindow.webContents.on('will-navigate', (e, target) => {
    if (new URL(target).origin !== origin) {
      e.preventDefault();
      shell.openExternal(target);
    }
  });
  mainWindow.webContents.setWindowOpenHandler(({ url: target }) => {
    if (new URL(target).origin === origin) return { action: 'allow', overrideBrowserWindowOptions: { icon: ICON, autoHideMenuBar: true } };
    if (/^https?:/i.test(target)) shell.openExternal(target);
    return { action: 'deny' };
  });
  mainWindow.webContents.on('context-menu', (_e, p) => buildContextMenu(p).popup({ window: mainWindow }));
  mainWindow.once('ready-to-show', () => {
    mainWindow.maximize();
    mainWindow.show();
    mainWindow.focus();
    splash?.close();
  });
  mainWindow.on('closed', () => {
    mainWindow = null;
  });
  mainWindow.loadURL(url);
}

function buildContextMenu(p) {
  const items = [];
  if (p.isEditable) {
    items.push(
      { role: 'undo', label: 'Hoàn tác' },
      { role: 'redo', label: 'Làm lại' },
      { type: 'separator' },
      { role: 'cut', label: 'Cắt' },
      { role: 'copy', label: 'Sao chép' },
      { role: 'paste', label: 'Dán' },
      { role: 'pasteAndMatchStyle', label: 'Dán dạng văn bản thuần' },
      { type: 'separator' },
      { role: 'selectAll', label: 'Chọn tất cả' },
    );
  } else if (p.selectionText) {
    items.push({ role: 'copy', label: 'Sao chép' }, { role: 'selectAll', label: 'Chọn tất cả' });
  } else {
    items.push({ label: 'Tải lại trang', accelerator: 'CmdOrCtrl+R', click: () => mainWindow?.reload() });
  }
  if (p.mediaType === 'image' && p.srcURL) {
    items.push({ type: 'separator' }, { label: 'Lưu ảnh thành…', click: () => mainWindow?.webContents.downloadURL(p.srcURL) });
  }
  return Menu.buildFromTemplate(items);
}

async function openDataFolder() {
  try {
    const r = await fetch(`http://${HOST}:${port}/api/system/info`);
    const info = await r.json();
    await shell.openPath(info.data_dir);
  } catch (e) {
    dialog.showErrorBox(TITLE, `Không mở được thư mục dữ liệu: ${e}`);
  }
}
const clickInPage = (selector) =>
  mainWindow?.webContents.executeJavaScript(`document.querySelector(${JSON.stringify(selector)})?.click()`).catch(() => {});

function buildAppMenu() {
  const template = [
    ...(IS_MAC ? [{ role: 'appMenu', label: TITLE }] : []),
    {
      label: 'Tệp',
      submenu: [
        { label: 'Mở thư mục dữ liệu', accelerator: 'CmdOrCtrl+Shift+O', click: openDataFolder },
        { label: 'Cài đặt hệ thống…', accelerator: 'CmdOrCtrl+,', click: () => clickInPage('button[title^="Cài đặt hệ thống"]') },
        { type: 'separator' },
        { label: 'Mở thư mục nhật ký (log)', click: () => shell.openPath(logDir()) },
        { type: 'separator' },
        IS_MAC ? { role: 'close', label: 'Đóng cửa sổ' } : { role: 'quit', label: 'Thoát', accelerator: 'Alt+F4' },
      ],
    },
    {
      label: 'Chỉnh sửa',
      submenu: [
        { role: 'undo', label: 'Hoàn tác' },
        { role: 'redo', label: 'Làm lại' },
        { type: 'separator' },
        { role: 'cut', label: 'Cắt' },
        { role: 'copy', label: 'Sao chép' },
        { role: 'paste', label: 'Dán' },
        { role: 'pasteAndMatchStyle', label: 'Dán dạng văn bản thuần' },
        { role: 'delete', label: 'Xóa' },
        { role: 'selectAll', label: 'Chọn tất cả' },
      ],
    },
    {
      label: 'Xem',
      submenu: [
        { role: 'reload', label: 'Tải lại' },
        { label: 'Tải lại', accelerator: 'F5', visible: false, acceleratorWorksWhenHidden: true, click: () => mainWindow?.reload() },
        { role: 'forceReload', label: 'Tải lại (bỏ bộ nhớ đệm)' },
        { type: 'separator' },
        { role: 'resetZoom', label: 'Cỡ chữ mặc định' },
        { role: 'zoomIn', label: 'Phóng to', accelerator: 'CmdOrCtrl+=' },
        { role: 'zoomIn', label: 'Phóng to', accelerator: 'CmdOrCtrl+Plus', visible: false, acceleratorWorksWhenHidden: true },
        { role: 'zoomOut', label: 'Thu nhỏ' },
        { type: 'separator' },
        { role: 'togglefullscreen', label: 'Toàn màn hình' },
        { role: 'toggleDevTools', label: 'Công cụ nhà phát triển' },
      ],
    },
    { role: 'windowMenu', label: 'Cửa sổ' },
    {
      label: 'Trợ giúp',
      submenu: [
        {
          label: `Giới thiệu ${TITLE}`,
          click: () =>
            dialog.showMessageBox(mainWindow ?? undefined, {
              type: 'info',
              title: TITLE,
              message: `${TITLE} ${app.getVersion()}`,
              detail: `Ngân hàng câu hỏi & tạo đề thi Hóa học THPT.\nMáy chủ nội bộ: http://${HOST}:${port}/\nCấu hình: ${configDir()}`,
              icon: ICON,
            }),
        },
      ],
    },
  ];
  Menu.setApplicationMenu(Menu.buildFromTemplate(template));
}

// ------------------------------------------------------------------ IPC cho giao diện
ipcMain.handle('chembank:pick-folder', async (e, initial) => {
  const win = BrowserWindow.fromWebContents(e.sender) ?? mainWindow;
  const r = await dialog.showOpenDialog(win, {
    title: 'Chọn thư mục lưu trữ dữ liệu ChemBank Studio',
    defaultPath: initial && fs.existsSync(initial) ? initial : app.getPath('documents'),
    properties: ['openDirectory', 'createDirectory', 'promptToCreate'],
    buttonLabel: 'Chọn thư mục này',
  });
  return r.canceled || !r.filePaths.length ? null : r.filePaths[0];
});
ipcMain.handle('chembank:open-path', (_e, p) => (typeof p === 'string' && p ? shell.openPath(p) : ''));
ipcMain.handle('chembank:version', () => app.getVersion());

// ------------------------------------------------------------------ khởi động / thoát
async function fatal(message) {
  splashStatus(message, true);
  const detail = backendLog.join('').split(/\r?\n/).filter(Boolean).slice(-12).join('\n');
  const r = await dialog.showMessageBox(splash ?? mainWindow ?? undefined, {
    type: 'error',
    title: TITLE,
    message,
    detail: `${detail || 'Không có thông tin thêm.'}\n\nNhật ký: ${path.join(logDir(), 'chembank.log')}`,
    buttons: ['Mở thư mục nhật ký', 'Thoát'],
    defaultId: 1,
  });
  if (r.response === 0) await shell.openPath(logDir());
  quitting = true;
  await stopBackend();
  app.exit(1);
}

async function boot() {
  buildAppMenu();
  createSplash();
  session.defaultSession.on('will-download', (_e, item) => {
    // hiện hộp thoại "Lưu thành" gốc của HĐH, mặc định thư mục Tài liệu
    item.setSaveDialogOptions({ title: 'Lưu file', defaultPath: path.join(app.getPath('documents'), item.getFilename()) });
  });
  try {
    port = await findPort(Number(process.env.CHEMBANK_PORT) || PREFERRED_PORT);
  } catch (e) {
    return fatal(`Không tìm được cổng mạng trống: ${e}`);
  }
  splashStatus('Đang khởi động máy chủ dữ liệu…');
  const child = startBackend();
  const slow = setTimeout(() => splashStatus('Đang chuẩn bị cơ sở dữ liệu (lần đầu có thể lâu hơn)…'), 6000);
  const h = await waitHealthy(child);
  clearTimeout(slow);
  if (!h) return fatal('Máy chủ ChemBank không khởi động được.');
  splashStatus('Đang mở giao diện…');
  createMainWindow(`http://${HOST}:${port}/`);
}

if (!app.requestSingleInstanceLock()) {
  app.quit(); // đã có một cửa sổ ChemBank đang chạy => cửa sổ đó được đưa lên trước
} else {
  app.setAppUserModelId('vn.chembank.studio');
  app.on('second-instance', () => {
    const w = mainWindow ?? splash;
    if (w) {
      if (w.isMinimized()) w.restore();
      w.show();
      w.focus();
    }
  });
  app.whenReady().then(boot);
  // Tắt cửa sổ = thoát ứng dụng (cả macOS) => backend được tắt theo, không chiếm RAM.
  app.on('window-all-closed', () => app.quit());
  app.on('before-quit', (e) => {
    if (quitting) return;
    quitting = true;
    if (backend) {
      e.preventDefault();
      stopBackend().finally(() => app.quit());
    }
  });
}
