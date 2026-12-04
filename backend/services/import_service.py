"""Import hàng loạt: parse file (.docx/.json) -> xem trước -> commit cấp Smart ID."""
from __future__ import annotations

from pathlib import Path

from fastapi import HTTPException
from sqlalchemy.orm import Session

from backend.parsers.docx_parser import parse_docx
from backend.parsers.json_parser import parse_json
from backend.schemas import QuestionCreate
from backend.schemas.imports import CommitIn
from backend.services import question_service, taxonomy_service

MAX_FILE_BYTES = 30 * 1024 * 1024


def parse_file(db: Session, filename: str, data: bytes) -> dict:
    if len(data) > MAX_FILE_BYTES:
        raise HTTPException(400, "File vượt quá 30 MB.")
    ext = Path(filename or "").suffix.lower()
    if ext == ".docx":
        try:
            questions, general = parse_docx(data)
        except Exception as e:  # file hỏng / không phải docx thật
            raise HTTPException(400, f"Không đọc được file Word: {e}") from e
        fmt = "docx"
    elif ext == ".json":
        questions, general = parse_json(data)
        fmt = "json"
    elif ext == ".doc":
        raise HTTPException(400, "Định dạng .doc (Word 97-2003) chưa hỗ trợ — hãy 'Save As' sang .docx.")
    else:
        raise HTTPException(400, "Chỉ hỗ trợ file .docx hoặc .json.")

    # Gắn sẵn node_id nếu file ghi [Mã nhánh: ...] khớp cây
    nodes = taxonomy_service.load_nodes(db)
    for q in questions:
        if not q.node_path and q.smart_id and "-" in q.smart_id:
            # Suy ra nhánh từ tiền tố của Smart ID: HSG-DP-D01-BT-0001 -> HSG-DP-D01-BT
            guess = taxonomy_service.node_by_path_code(nodes, q.smart_id.rsplit("-", 1)[0])
            if guess:
                q.node_id = guess.id
            continue
        if q.node_path:
            node = taxonomy_service.node_by_path_code(nodes, q.node_path)
            if node:
                q.node_id = node.id
            else:
                q.warnings.append(f"Mã nhánh '{q.node_path}' không có trong cây phân loại.")
    return {
        "source_name": filename,
        "format": fmt,
        "items": [q.to_dict() for q in questions],
        "warnings": general,
    }


def commit(db: Session, data: CommitIn) -> dict:
    created, errors = [], []
    for item in data.items:
        try:
            nodes = taxonomy_service.load_nodes(db)
            target = taxonomy_service.resolve_import_target(db, nodes, item.node_id, item.form_name, item.category)
            payload = QuestionCreate(
                node_id=target.id,
                qtype=item.qtype,
                level=item.level,
                category=item.category,
                content=item.content,
                options=item.options,
                answer=item.answer,
                solution=item.solution,
                images=item.images,
                tags=item.tags,
                source=item.source,
                smart_id=item.smart_id or None,
            )
            out = question_service.create_question(db, payload)  # commit (kèm nhánh mới tạo)
            created.append({"key": item.key, "id": out["id"], "smart_id": out["smart_id"]})
        except HTTPException as e:
            db.rollback()
            detail = e.detail if isinstance(e.detail, str) else str(e.detail)
            errors.append({"key": item.key, "message": detail})
        except Exception as e:  # noqa: BLE001 — báo lỗi từng câu, không dừng cả lô
            db.rollback()
            errors.append({"key": item.key, "message": f"Lỗi không xác định: {e}"})
    return {"created": created, "errors": errors}
