"""GĐ5: lưu trữ phân tách — đóng gói một Khối/nhánh hoặc một Năm học ra gói .zip độc lập,
tùy chọn xóa khỏi CSDL chính, và nạp lại bất cứ lúc nào.

Gói = manifest.json (tóm tắt) + archive.json (câu hỏi + đường dẫn cây) + images/.
Gói được lưu trong data/archives/ (tải về được) và chỉ xóa câu khỏi CSDL SAU KHI gói đã ghi + kiểm tra xong.
"""
from __future__ import annotations

import json
import re
import unicodedata
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.config import APP_VERSION, ARCHIVES_DIR, IMAGES_DIR, MAX_TAXONOMY_DEPTH
from backend.models import Exam, ExamQuestion, Question, TaxonomyNode
from backend.services import image_service as img_svc
from backend.services.maintenance_service import SAFE_NAME_RE, image_usage, question_image_refs
from backend.services.question_service import usage_counts
from backend.services.stats_service import school_year_range
from backend.services.taxonomy_service import load_nodes, path_of, subtree_ids

FORMAT = "chembank-archive"
YEAR_RE = re.compile(r"^\d{4}-\d{4}$")


def _slug(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_")[:40] or "LuuTru"


def _select(db: Session, node_id: Optional[int], school_year: Optional[str]) -> tuple[list[Question], str]:
    if node_id is None and not school_year:
        raise HTTPException(422, "Chọn một nhánh (Khối/Chương) hoặc một năm học để lưu trữ.")
    stmt = select(Question)
    labels = []
    nodes = load_nodes(db)
    if node_id is not None:
        if node_id not in nodes:
            raise HTTPException(404, "Không tìm thấy nhánh.")
        stmt = stmt.where(Question.node_id.in_(subtree_ids(node_id, nodes)))
        labels.append(" › ".join(n.name for n in path_of(node_id, nodes)))
    if school_year:
        if not YEAR_RE.match(school_year):
            raise HTTPException(422, "Năm học dạng 2024-2025.")
        start, end = school_year_range(school_year)
        stmt = stmt.where(Question.created_at >= start, Question.created_at < end)
        labels.append(f"Năm học {school_year}")
    return list(db.scalars(stmt.order_by(Question.smart_id)).all()), " · ".join(labels)


def preview(db: Session, node_id: Optional[int], school_year: Optional[str]) -> dict:
    qs, label = _select(db, node_id, school_year)
    usage = usage_counts(db, (q.id for q in qs))
    return {"label": label, "count": len(qs), "used": sum(1 for q in qs if usage.get(q.id))}


def _q_dict(q: Question, nodes, usage: dict[int, int], titles: dict[int, list[str]]) -> dict:
    return {
        "smart_id": q.smart_id,
        "seq": q.seq,
        "path": [{"code": n.code, "name": n.name, "kind": n.kind} for n in path_of(q.node_id, nodes)],
        "qtype": q.qtype,
        "level": q.level,
        "category": q.category,
        "content": q.content,
        "options": q.options or [],
        "answer": q.answer or "",
        "solution": q.solution or "",
        "images": q.images or [],
        "tags": q.tags or "",
        "source": q.source or "",
        "created_at": q.created_at.isoformat() if q.created_at else None,
        "updated_at": q.updated_at.isoformat() if q.updated_at else None,
        "usage_count": usage.get(q.id, 0),
        "used_in": titles.get(q.id, []),
    }


def create_archive(db: Session, node_id: Optional[int], school_year: Optional[str],
                   remove: bool, keep_used: bool) -> dict:
    qs, label = _select(db, node_id, school_year)
    if not qs:
        raise HTTPException(422, "Không có câu hỏi nào phù hợp để lưu trữ.")
    nodes = load_nodes(db)
    usage = usage_counts(db, (q.id for q in qs))
    titles: dict[int, list[str]] = {}
    for qid, title in db.execute(
        select(ExamQuestion.question_id, Exam.title).join(Exam, Exam.id == ExamQuestion.exam_id)
        .where(ExamQuestion.question_id.in_([q.id for q in qs]))
    ).all():
        titles.setdefault(qid, []).append(title)

    images = sorted({n for q in qs for n in question_image_refs(q) if (IMAGES_DIR / n).is_file()})
    created = datetime.now()
    manifest = {
        "format": FORMAT,
        "version": 1,
        "app_version": APP_VERSION,
        "created_at": created.isoformat(timespec="seconds"),
        "label": label,
        "filter": {"node_id": node_id, "school_year": school_year},
        "questions": len(qs),
        "images": len(images),
    }
    ARCHIVES_DIR.mkdir(parents=True, exist_ok=True)
    name = f"LuuTru_{_slug(label)}_{created:%Y-%m-%d_%H%M%S}.zip"
    path = ARCHIVES_DIR / name
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, allowZip64=True) as zf:
        zf.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))
        zf.writestr("archive.json", json.dumps({**manifest, "items": [_q_dict(q, nodes, usage, titles) for q in qs]},
                                               ensure_ascii=False))
        for n in images:
            zf.write(IMAGES_DIR / n, f"images/{n}", compress_type=zipfile.ZIP_STORED)

    # Kiểm tra gói trước khi xóa bất cứ thứ gì
    with zipfile.ZipFile(path) as zf:
        if zf.testzip() is not None or len(json.loads(zf.read("archive.json"))["items"]) != len(qs):
            path.unlink(missing_ok=True)
            raise HTTPException(500, "Kiểm tra gói lưu trữ thất bại — chưa xóa gì khỏi CSDL.")

    removed = kept = 0
    removed_images = 0
    if remove:
        victims = [q for q in qs if not (keep_used and usage.get(q.id))]
        kept = len(qs) - len(victims)
        candidate_imgs = {n for q in victims for n in question_image_refs(q)}
        for q in victims:
            db.delete(q)
        db.commit()
        removed = len(victims)
        still_used = image_usage(db)
        to_remove = [n for n in candidate_imgs if n not in still_used]
        img_svc.remove_files(to_remove)
        removed_images = len(to_remove)
    return {"name": name, "label": label, "archived": len(qs), "images": len(images),
            "removed": removed, "kept_used": kept, "removed_images": removed_images}


def list_archives() -> list[dict]:
    if not ARCHIVES_DIR.is_dir():
        return []
    out = []
    for p in sorted(ARCHIVES_DIR.glob("*.zip"), key=lambda p: p.stat().st_mtime, reverse=True):
        info: dict = {}
        try:
            with zipfile.ZipFile(p) as zf:
                info = json.loads(zf.read("manifest.json"))
        except Exception:
            info = {}
        out.append({
            "name": p.name,
            "size": p.stat().st_size,
            "label": info.get("label", ""),
            "questions": info.get("questions", 0),
            "images": info.get("images", 0),
            "created_at": info.get("created_at"),
            "valid": info.get("format") == FORMAT,
        })
    return out


def archive_path(name: str) -> Path:
    path = (ARCHIVES_DIR / name).resolve()
    if path.parent != ARCHIVES_DIR.resolve() or not SAFE_NAME_RE.match(name) or not path.is_file():
        raise HTTPException(404, "Không tìm thấy gói lưu trữ.")
    return path


def _ensure_path(db: Session, nodes: dict[int, TaxonomyNode], path: list[dict], created: list[int]) -> TaxonomyNode:
    parent: Optional[TaxonomyNode] = None
    for depth, item in enumerate(path[:MAX_TAXONOMY_DEPTH], 1):
        code = str(item.get("code") or "").upper()
        siblings = [n for n in nodes.values() if n.parent_id == (parent.id if parent else None)]
        match = next((n for n in siblings if n.code == code), None)
        if match is None:
            match = TaxonomyNode(
                parent_id=parent.id if parent else None, level=depth, name=str(item.get("name") or code),
                code=code, kind=item.get("kind"), sort_order=max((s.sort_order for s in siblings), default=-1) + 1,
            )
            db.add(match)
            db.flush()
            nodes[match.id] = match
            created.append(match.id)
        parent = match
    if parent is None:
        raise HTTPException(422, "Câu hỏi trong gói thiếu đường dẫn cây phân loại.")
    return parent


def _parse_dt(v) -> Optional[datetime]:
    try:
        return datetime.fromisoformat(v) if v else None
    except (TypeError, ValueError):
        return None


def import_archive(db: Session, zip_path: Path) -> dict:
    try:
        zf = zipfile.ZipFile(zip_path)
    except zipfile.BadZipFile:
        raise HTTPException(422, "File không phải gói .zip hợp lệ.")
    with zf:
        try:
            data = json.loads(zf.read("archive.json"))
        except KeyError:
            raise HTTPException(422, "Gói không có archive.json — không phải gói lưu trữ ChemBank Studio.")
        if data.get("format") != FORMAT:
            raise HTTPException(422, "Sai định dạng gói lưu trữ.")
        members = set(zf.namelist())
        nodes = load_nodes(db)
        existing = set(db.scalars(select(Question.smart_id)).all())
        created_nodes: list[int] = []
        created, skipped = 0, []
        image_map: dict[str, str] = {}
        copied = 0
        for it in data.get("items", []):
            sid = str(it.get("smart_id") or "").upper()
            if not sid or sid in existing:
                skipped.append(sid)
                continue
            node = _ensure_path(db, nodes, it.get("path") or [], created_nodes)
            # Ảnh: chép về; trùng tên nhưng khác nội dung => đặt tên mới
            refs = set()
            for field in ("content", "solution", "answer"):
                refs |= set(img_svc.find_refs(it.get(field) or ""))
            for o in it.get("options") or []:
                if isinstance(o, dict):
                    refs |= set(img_svc.find_refs(str(o.get("content", ""))))
            refs |= {x for x in it.get("images") or [] if isinstance(x, str)}
            for ref in refs:
                if ref in image_map or not SAFE_NAME_RE.match(ref) or f"images/{ref}" not in members:
                    continue
                blob = zf.read(f"images/{ref}")
                dst = IMAGES_DIR / ref
                if dst.exists() and dst.read_bytes() != blob:
                    stem, ext, n = dst.stem, dst.suffix, 2
                    while (IMAGES_DIR / f"{stem}-{n}{ext}").exists():
                        n += 1
                    dst = IMAGES_DIR / f"{stem}-{n}{ext}"
                if not dst.exists():
                    dst.write_bytes(blob)
                    copied += 1
                image_map[ref] = dst.name
            mapping = {k: v for k, v in image_map.items() if k != v}
            q = Question(
                smart_id=sid, seq=int(it.get("seq") or 0), node_id=node.id,
                qtype=it.get("qtype") or "MCQ", level=it.get("level") or "NB",
                category=it.get("category") or node.kind or "LT",
                content=img_svc.replace_refs(it.get("content") or "", mapping),
                options=[{**o, "content": img_svc.replace_refs(str(o.get("content", "")), mapping)}
                         for o in it.get("options") or [] if isinstance(o, dict)],
                answer=img_svc.replace_refs(it.get("answer") or "", mapping),
                solution=img_svc.replace_refs(it.get("solution") or "", mapping),
                images=[mapping.get(x, x) for x in it.get("images") or []],
                tags=it.get("tags") or "", source=it.get("source") or "",
            )
            if (ca := _parse_dt(it.get("created_at"))) is not None:
                q.created_at = ca
            if (ua := _parse_dt(it.get("updated_at"))) is not None:
                q.updated_at = ua
            db.add(q)
            existing.add(sid)
            created += 1
            if created % 500 == 0:
                db.flush()
        db.commit()
    return {"created": created, "skipped_existing": len(skipped), "skipped_ids": skipped[:50],
            "nodes_created": len(created_nodes), "images_copied": copied, "label": data.get("label", "")}


def delete_archive(name: str) -> None:
    archive_path(name).unlink()
