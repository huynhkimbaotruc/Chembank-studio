#!/usr/bin/env python3
"""ChemBank Studio — quay mã nguồn về một mốc (checkpoint) đã lưu trong Git.

Cách dùng (chạy trong thư mục dự án):
    Windows : py restore_checkpoint.py
    macOS   : python3 restore_checkpoint.py

    --list          chỉ in danh sách mốc rồi thoát
    --all           hiện cả các commit thường (mặc định chỉ hiện mốc có tag + 15 commit gần nhất)
    --to <mốc>      chọn thẳng mốc (tag hoặc mã commit), không hỏi số thứ tự
    --yes           không hỏi xác nhận

An toàn:
  * KHÔNG xóa lịch sử: tạo một commit MỚI đưa mã nguồn về đúng nội dung của mốc đã chọn,
    nên luôn quay lại được trạng thái trước đó (tag `backup-before-restore-<thời gian>`).
  * Thay đổi chưa lưu được tự commit trước khi khôi phục, không mất gì.
  * KHÔNG chạm tới dữ liệu trong data/ (CSDL, ảnh, gói lưu trữ, bản sao lưu) — chúng nằm ngoài Git.
Chỉ dùng thư viện chuẩn của Python (3.8+).
"""
from __future__ import annotations

import argparse
import os
import shutil
import socket
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SEP = "\x1f"
RECENT = 15
APP_PORT = 8765

for stream in (sys.stdout, sys.stderr):
    try:
        stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    except Exception:
        pass


def find_git() -> str:
    git = shutil.which("git")
    if git:
        return git
    if os.name == "nt":
        for base in (os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)"), os.environ.get("LOCALAPPDATA")):
            if base:
                for sub in (r"Git\cmd\git.exe", r"Programs\Git\cmd\git.exe"):
                    p = Path(base) / sub
                    if p.is_file():
                        return str(p)
    print("Không tìm thấy Git trên máy này.")
    if os.name == "nt":
        print("  → Cài Git for Windows tại https://git-scm.com/download/win (để mặc định mọi lựa chọn), rồi mở lại cửa sổ lệnh.")
    else:
        print("  → Trên macOS chạy lệnh:  xcode-select --install   (hoặc cài từ https://git-scm.com/download/mac)")
    sys.exit(2)


GIT = ""


def git(*args: str, check: bool = True) -> str:
    cmd = [GIT, "-c", "core.quotepath=false", "-c", "i18n.logOutputEncoding=utf-8", *args]
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if check and r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} thất bại:\n{(r.stderr or r.stdout).strip()}")
    return r.stdout.strip()


def ensure_identity() -> None:
    """Commit cần tên tác giả; nếu máy chưa cấu hình thì đặt tên chung cho riêng kho này."""
    if not git("config", "user.name", check=False):
        git("config", "user.name", "ChemBank Studio")
    if not git("config", "user.email", check=False):
        git("config", "user.email", "chembank-studio@localhost")


def app_running() -> bool:
    try:
        with socket.create_connection(("127.0.0.1", APP_PORT), timeout=0.3):
            return True
    except OSError:
        return False


class Checkpoint:
    def __init__(self, sha: str, date: str, refs: str, subject: str):
        self.sha = sha
        self.date = date
        self.subject = subject
        self.tags = [r.strip()[len("tag: "):] for r in refs.split(",") if r.strip().startswith("tag: ")]
        self.is_head = "HEAD" in refs

    @property
    def label(self) -> str:
        return self.tags[0] if self.tags else self.sha[:8]


def load_checkpoints(show_all: bool) -> list[Checkpoint]:
    fmt = SEP.join(["%H", "%ad", "%D", "%s"])
    out = git("log", "--all", "--date-order", f"--format={fmt}", "--date=format:%d/%m/%Y %H:%M")
    items = []
    for i, line in enumerate(l for l in out.splitlines() if l):
        sha, date, refs, subject = (line.split(SEP) + ["", "", "", ""])[:4]
        cp = Checkpoint(sha, date, refs, subject)
        if show_all or cp.tags or cp.is_head or i < RECENT:
            items.append(cp)
    return items


def print_list(items: list[Checkpoint]) -> None:
    head = git("rev-parse", "HEAD")
    names = [", ".join(cp.tags) if cp.tags else cp.sha[:8] for cp in items]
    w = min(60, max([len("Mốc / commit")] + [len(n) for n in names]))
    print()
    print(f" STT  Thời gian         {'Mốc / commit':{w + 2}s}  Mô tả")
    print(f" ───  ────────────────  {'─' * (w + 2)}  " + "─" * 40)
    for n, (cp, name) in enumerate(zip(items, names), 1):
        mark = "▶" if cp.sha == head else " "
        star = "★" if cp.tags else " "
        print(f"{mark}{n:>3}  {cp.date:16s}  {star} {name[:w]:{w}s}  {cp.subject}")
    print()
    print(" ▶ = mã nguồn đang dùng    ★ = mốc có tên (tag)")


def ask(prompt: str) -> str:
    # bỏ ký tự BOM (PowerShell 5.1 chèn khi chuyển dữ liệu qua đường ống) và khoảng trắng
    return input(prompt).replace("\ufeff", "").strip().lower()


def dirty() -> bool:
    return bool(git("status", "--porcelain"))


def restore(target: str, assume_yes: bool) -> None:
    target_sha = git("rev-parse", "--verify", f"{target}^{{commit}}")
    head_sha = git("rev-parse", "HEAD")
    subject = git("log", "-1", "--format=%s", target_sha)
    date = git("log", "-1", "--format=%ad", "--date=format:%d/%m/%Y %H:%M", target_sha)
    tags = git("tag", "--points-at", target_sha).split()
    name = tags[0] if tags else target_sha[:8]

    diff = git("diff", "--stat", head_sha, target_sha)
    if target_sha == head_sha or (not diff and not dirty()):
        print(f"Mã nguồn hiện tại đã giống mốc {name}. Không cần khôi phục.")
        return

    print(f"\nSẽ đưa mã nguồn về mốc: {name}  ({date})")
    print(f"  Mô tả: {subject}")
    if diff:
        print("  Các file sẽ thay đổi:")
        for line in diff.splitlines()[-12:]:
            print("   ", line)
    if dirty():
        print("  * Có thay đổi chưa lưu — sẽ được tự commit trước khi khôi phục (không mất).")
    print("  * Dữ liệu trong data/ (câu hỏi, ảnh, sao lưu) KHÔNG bị ảnh hưởng.")
    if app_running():
        print(f"\n  ⚠ ChemBank Studio có vẻ đang chạy (cổng {APP_PORT}). Nên đóng cửa sổ ứng dụng trước khi khôi phục.")
    if not assume_yes:
        ans = ask("\nTiếp tục? (c = có / k = không): ")
        if ans not in ("c", "co", "có", "y", "yes"):
            print("Đã hủy, không thay đổi gì.")
            return

    ensure_identity()
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    if dirty():
        git("add", "-A")  # file trong .gitignore (data/...) không bị đưa vào
        git("commit", "-m", f"chore: Tu dong luu truoc khi khoi phuc ve {name}")
        print("✓ Đã lưu các thay đổi chưa commit.")
    safety = f"backup-before-restore-{stamp}"
    git("tag", "-a", safety, "-m", f"Trang thai truoc khi khoi phuc ve {name}")
    print(f"✓ Đã tạo mốc an toàn: {safety}")

    # Đưa index + thư mục làm việc về đúng cây của mốc (xóa file được Git quản lý mà mốc không có;
    # file bị bỏ qua như data/ không bị đụng tới), rồi ghi thành một commit mới.
    git("read-tree", "-u", "--reset", target_sha)
    if git("diff", "--cached", "--name-only"):
        git("commit", "-m", f"restore: Quay ma nguon ve moc {name} ({date})",
            "-m", f"Khoi phuc bang restore_checkpoint.py. Trang thai truoc do: tag {safety}.")
    print(f"✓ Mã nguồn đã về mốc {name}.")
    print()
    print("Tiếp theo: chạy lại start_windows.bat / start_mac.command — giao diện sẽ tự build lại.")
    print(f"Muốn quay lại như trước khi khôi phục: chạy lại script và chọn mốc {safety}.")


def main() -> None:
    global GIT
    ap = argparse.ArgumentParser(description="Quay mã nguồn ChemBank Studio về một mốc Git đã lưu.")
    ap.add_argument("--list", action="store_true", help="chỉ in danh sách mốc")
    ap.add_argument("--all", action="store_true", help="hiện mọi commit")
    ap.add_argument("--to", metavar="MOC", help="tag hoặc mã commit cần quay về")
    ap.add_argument("--yes", action="store_true", help="không hỏi xác nhận")
    args = ap.parse_args()

    GIT = find_git()
    try:
        if git("rev-parse", "--is-inside-work-tree", check=False) != "true" or not (ROOT / ".git").exists():
            print(f"Thư mục {ROOT} chưa phải kho Git. Hãy nhờ Claude khởi tạo Git trước (xem CLAUDE.md mục 0).")
            sys.exit(2)
        if args.to:
            restore(args.to, args.yes)
            return
        items = load_checkpoints(args.all)
        print_list(items)
        if args.list:
            return
        while True:
            raw = ask("\nNhập STT mốc muốn quay về (Enter = thoát, a = hiện tất cả commit): ")
            if not raw:
                print("Đã thoát, không thay đổi gì.")
                return
            if raw == "a":
                items = load_checkpoints(True)
                print_list(items)
                continue
            if raw.isdigit() and 1 <= int(raw) <= len(items):
                restore(items[int(raw) - 1].sha, args.yes)
                return
            print(f"Số không hợp lệ, chọn từ 1 đến {len(items)}.")
    except RuntimeError as e:
        print(f"\nLỗi: {e}")
        print("Không có thay đổi nào bị mất; chạy `git status` để kiểm tra.")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\nĐã hủy.")


if __name__ == "__main__":
    main()
