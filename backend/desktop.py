"""Launcher cho bản Desktop (điểm vào khi đóng gói bằng PyInstaller…).

    python -m backend.desktop               # chạy như bản Desktop từ mã nguồn (cần frontend/dist)
    python -m backend.desktop --no-browser  # không tự mở trình duyệt (kiểm thử)
    python -m backend.desktop --port 8123   # cổng ưu tiên (mặc định 8000; bận => tự tìm cổng trống)

Kiến trúc 2 tiến trình:
  launcher (tiến trình này) ──spawn──> máy chủ (`--serve`: FastAPI + uvicorn, phục vụ cả API lẫn giao diện)
  - launcher chọn cổng, chờ GET /api/health trả lời (= migration/seed xong) rồi mới mở giao diện;
  - máy chủ thoát với mã RESTART_CODE (do POST /api/system/restart, VD sau khi đổi thư mục dữ liệu)
    => launcher khởi động lại máy chủ trên CÙNG cổng, giao diện đang mở chỉ cần tải lại;
  - mã 0 (POST /api/system/shutdown) => launcher thoát.
Chỉ một bản chạy cùng lúc: mở lần 2 thì chỉ mở lại giao diện của bản đang chạy (instance.json).
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path
from typing import Optional

from backend import app_paths

RESTART_CODE = 3
HEALTH_TIMEOUT = 120
DEFAULT_PORT = 8000
HOST = "127.0.0.1"
log = logging.getLogger("chembank.desktop")


# ---------------------------------------------------------------- tiện ích
def port_free(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind((HOST, port))
            return True
        except OSError:
            return False


def find_port(preferred: int) -> int:
    if preferred and port_free(preferred):
        return preferred
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind((HOST, 0))
        return s.getsockname()[1]


def health(port: int, timeout: float = 1.0) -> Optional[dict]:
    try:
        with urllib.request.urlopen(f"http://{HOST}:{port}/api/health", timeout=timeout) as r:
            data = json.loads(r.read().decode("utf-8"))
            return data if data.get("app") == "chembank-studio" and data.get("ready") else None
    except Exception:
        return None


def wait_ready(port: int, proc: subprocess.Popen, timeout: float = HEALTH_TIMEOUT) -> Optional[dict]:
    end = time.time() + timeout
    while time.time() < end:
        if proc.poll() is not None:
            return None
        h = health(port, 0.5)
        if h:
            return h
        time.sleep(0.25)
    return None


def instance_file() -> Path:
    return app_paths.config_dir() / "instance.json"


def running_instance() -> Optional[int]:
    try:
        port = int(json.loads(instance_file().read_text(encoding="utf-8"))["port"])
    except Exception:
        return None
    return port if health(port) else None


def setup_logging() -> None:
    """Bản đóng gói dạng cửa sổ không có console => ghi log ra file trong thư mục cấu hình."""
    handlers: list[logging.Handler] = []
    if sys.stdout is None or sys.stderr is None:
        log_dir = app_paths.config_dir() / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        f = open(log_dir / "chembank.log", "a", encoding="utf-8", buffering=1)  # noqa: SIM115
        sys.stdout = sys.stdout or f
        sys.stderr = sys.stderr or f
        handlers.append(logging.StreamHandler(f))
    else:
        handlers.append(logging.StreamHandler())
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s", handlers=handlers)


def open_ui(url: str) -> None:
    # Bước đóng gói sau: thay bằng cửa sổ riêng (pywebview). Hiện mở bằng trình duyệt mặc định.
    webbrowser.open(url)


def _pid_alive(pid: int) -> bool:
    if sys.platform == "win32":
        import ctypes

        k32 = ctypes.windll.kernel32
        h = k32.OpenProcess(0x00100000 | 0x1000, False, pid)  # SYNCHRONIZE | QUERY_LIMITED_INFORMATION
        if not h:
            return False
        try:
            return k32.WaitForSingleObject(h, 0) == 0x102  # WAIT_TIMEOUT = còn chạy
        finally:
            k32.CloseHandle(h)
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def watch_parent(pid: int) -> None:
    """Vỏ Desktop (Electron/launcher) bị tắt đột ngột => máy chủ tự thoát, không để tiến trình mồ côi giữ RAM."""

    def loop() -> None:
        while True:
            time.sleep(2)
            if not _pid_alive(pid):
                log.warning("Tiến trình cha %s đã thoát — tắt máy chủ.", pid)
                os._exit(0)

    threading.Thread(target=loop, daemon=True, name="parent-watchdog").start()


# ---------------------------------------------------------------- tiến trình máy chủ
def serve(port: int, parent_pid: Optional[int] = None) -> int:
    if parent_pid:
        watch_parent(parent_pid)
    os.environ["CHEMBANK_DESKTOP"] = "1"
    os.environ["CHEMBANK_PORT"] = str(port)
    import uvicorn

    from backend import runtime
    from backend.main import app

    server = uvicorn.Server(uvicorn.Config(app, host=HOST, port=port, log_level="info", log_config=None))
    result = {"code": 0}

    def stop(code: int) -> None:
        result["code"] = code
        server.should_exit = True

    runtime.restart_hook = lambda: stop(RESTART_CODE)
    runtime.shutdown_hook = lambda: stop(0)
    server.run()
    return result["code"]


def child_command(port: int) -> list[str]:
    tail = ["--serve", "--port", str(port), "--parent-pid", str(os.getpid())]
    if app_paths.is_frozen():
        return [sys.executable, *tail]
    return [sys.executable, "-m", "backend.desktop", *tail]


def launch(preferred_port: int, open_browser: bool) -> int:
    existing = running_instance()
    if existing:
        log.info("ChemBank Studio đang chạy ở cổng %s — mở lại giao diện.", existing)
        if open_browser:
            open_ui(f"http://{HOST}:{existing}/")
        return 0

    port = find_port(preferred_port)
    url = f"http://{HOST}:{port}/"
    env = {**os.environ, "CHEMBANK_DESKTOP": "1", "CHEMBANK_PORT": str(port), "PYTHONUTF8": "1"}
    first = True
    try:
        while True:
            proc = subprocess.Popen(child_command(port), cwd=str(app_paths.SOURCE_ROOT if not app_paths.is_frozen() else app_paths.install_dir()), env=env)
            h = wait_ready(port, proc)
            if not h:
                log.error("Máy chủ không khởi động được (mã thoát %s).", proc.poll())
                if proc.poll() is None:
                    proc.terminate()
                return 1
            log.info("Sẵn sàng: %s  (dữ liệu: %s)", url, h.get("data_dir"))
            if not h.get("frontend"):
                log.warning("Chưa có bản build giao diện (frontend/dist). Chạy: cd frontend && npm run build")
            app_paths.config_dir().mkdir(parents=True, exist_ok=True)
            instance_file().write_text(json.dumps({"port": port, "pid": os.getpid()}), encoding="utf-8")
            if first and open_browser:
                threading.Thread(target=open_ui, args=(url,), daemon=True).start()
            first = False
            code = proc.wait()
            if code == RESTART_CODE:
                log.info("Khởi động lại máy chủ…")
                continue
            return code
    except KeyboardInterrupt:
        log.info("Đang dừng…")
        if "proc" in locals() and proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(10)
            except subprocess.TimeoutExpired:
                proc.kill()
        return 0
    finally:
        try:
            instance_file().unlink()
        except OSError:
            pass


def main(argv: Optional[list[str]] = None) -> None:
    ap = argparse.ArgumentParser(prog="ChemBankStudio", description="ChemBank Studio — bản Desktop")
    ap.add_argument("--serve", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    ap.add_argument("--no-browser", action="store_true", help="không tự mở giao diện")
    ap.add_argument("--parent-pid", type=int, default=None, help=argparse.SUPPRESS)
    args = ap.parse_args(argv)
    setup_logging()
    if args.serve:
        sys.exit(serve(args.port, args.parent_pid))
    sys.exit(launch(args.port, not args.no_browser))


if __name__ == "__main__":
    main()
