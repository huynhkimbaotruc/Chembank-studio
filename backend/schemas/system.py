"""Cài đặt hệ thống (thư mục dữ liệu, khởi động lại) — chuẩn bị đóng gói Desktop."""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field


class SystemInfo(BaseModel):
    version: str
    mode: Literal["desktop", "source"]
    frozen: bool
    platform: str
    data_dir: str
    data_dir_source: Literal["env", "config", "default"]
    data_dir_warning: Optional[str] = None
    default_data_dir: str
    configured_data_dir: Optional[str] = None
    restart_pending: bool = False
    config_path: str
    needs_setup: bool
    env_override: bool
    can_restart: bool
    port: Optional[int] = None
    db_size: int


class FolderIn(BaseModel):
    path: str = Field(..., max_length=1024)


class FolderInfo(BaseModel):
    path: str
    exists: bool
    has_data: bool
    questions: Optional[int] = None
    db_size: int
    is_current: bool
    problem: Optional[str] = None


class DataDirIn(BaseModel):
    path: str = Field(..., max_length=1024)
    mode: Literal["use", "copy", "fresh"]


class DataDirOut(BaseModel):
    data_dir: str
    mode: str
    copied: Optional[dict] = None
    restart_required: bool
    can_restart: bool
    env_override: bool


class PickFolderIn(BaseModel):
    initial: Optional[str] = None


class PickFolderOut(BaseModel):
    path: Optional[str] = None
