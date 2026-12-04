from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.schemas import NextSmartIdOut, NodeCreate, NodeOut, NodeUpdate, ReorderIn, TreeOut
from backend.services import smart_id_service, taxonomy_service as svc

router = APIRouter(prefix="/api/taxonomy", tags=["taxonomy"])


@router.get("/tree", response_model=TreeOut)
def get_tree(db: Session = Depends(get_db)):
    return svc.build_tree(db)


@router.post("", response_model=NodeOut, status_code=201)
def create_node(data: NodeCreate, db: Session = Depends(get_db)):
    return svc.create_node(db, data)


@router.patch("/{node_id}", response_model=NodeOut)
def update_node(node_id: int, data: NodeUpdate, db: Session = Depends(get_db)):
    return svc.update_node(db, node_id, data)


@router.delete("/{node_id}")
def delete_node(node_id: int, force: bool = False, db: Session = Depends(get_db)):
    return svc.delete_node(db, node_id, force=force)


@router.post("/reorder")
def reorder(data: ReorderIn, db: Session = Depends(get_db)):
    svc.reorder(db, data)
    return {"ok": True}


@router.get("/{node_id}/next-smart-id", response_model=NextSmartIdOut)
def next_smart_id(node_id: int, db: Session = Depends(get_db)):
    nodes = svc.load_nodes(db)
    if node_id not in nodes:
        raise HTTPException(404, "Không tìm thấy nút phân loại.")
    prefix, seq, sid = smart_id_service.next_smart_id(db, node_id, nodes)
    return {"prefix": prefix, "seq": seq, "smart_id": sid, "category": svc.effective_kind(node_id, nodes)}
