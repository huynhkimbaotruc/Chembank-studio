"""Tác vụ nền đơn giản (1 tiến trình, chạy bằng thread) cho các thao tác dài: nén ảnh hàng loạt...

Client gọi API khởi tạo -> nhận `job_id` -> hỏi `GET /api/admin/jobs/{id}` để xem tiến độ.
Mỗi loại (`kind`) chỉ chạy 1 tác vụ cùng lúc.
"""
from __future__ import annotations

import threading
import time
import traceback
import uuid
from typing import Any, Callable, Optional

from fastapi import HTTPException


class Job:
    def __init__(self, kind: str, title: str):
        self.id = uuid.uuid4().hex[:12]
        self.kind = kind
        self.title = title
        self.status = "running"  # running | done | error
        self.done = 0
        self.total = 0
        self.message = ""
        self.result: dict[str, Any] = {}
        self.error: Optional[str] = None
        self.started_at = time.time()
        self.finished_at: Optional[float] = None

    def progress(self, done: int, total: Optional[int] = None, message: Optional[str] = None) -> None:
        self.done = done
        if total is not None:
            self.total = total
        if message is not None:
            self.message = message

    def to_dict(self) -> dict:
        end = self.finished_at or time.time()
        return {
            "id": self.id,
            "kind": self.kind,
            "title": self.title,
            "status": self.status,
            "done": self.done,
            "total": self.total,
            "message": self.message,
            "result": self.result,
            "error": self.error,
            "elapsed": round(end - self.started_at, 1),
        }


_jobs: dict[str, Job] = {}
_lock = threading.Lock()


def start(kind: str, title: str, fn: Callable[[Job], dict]) -> Job:
    with _lock:
        for j in _jobs.values():
            if j.kind == kind and j.status == "running":
                raise HTTPException(409, f"“{j.title}” đang chạy, vui lòng đợi xong.")
        job = Job(kind, title)
        _jobs[job.id] = job
        # giữ lại tối đa 20 tác vụ gần nhất
        for old in sorted(_jobs.values(), key=lambda j: j.started_at)[:-20]:
            if old.status != "running":
                _jobs.pop(old.id, None)

    def runner() -> None:
        try:
            job.result = fn(job) or {}
            job.status = "done"
        except HTTPException as e:
            job.status, job.error = "error", str(e.detail)
        except Exception as e:  # noqa: BLE001
            traceback.print_exc()
            job.status, job.error = "error", f"{type(e).__name__}: {e}"
        finally:
            job.finished_at = time.time()

    threading.Thread(target=runner, name=f"job-{kind}", daemon=True).start()
    return job


def get(job_id: str) -> dict:
    job = _jobs.get(job_id)
    if job is None:
        raise HTTPException(404, "Không tìm thấy tác vụ (có thể ứng dụng đã khởi động lại).")
    return job.to_dict()


def running() -> list[dict]:
    return [j.to_dict() for j in _jobs.values() if j.status == "running"]
