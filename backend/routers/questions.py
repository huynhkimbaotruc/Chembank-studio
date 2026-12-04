from __future__ import annotations

from typing import Literal, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.schemas import (
    QuestionCreate,
    QuestionDetail,
    QuestionPage,
    QuestionUpdate,
    ResolveIdsIn,
    ResolveIdsOut,
)
from backend.services import question_service as svc

router = APIRouter(prefix="/api/questions", tags=["questions"])


@router.get("", response_model=QuestionPage)
def list_questions(
    q: str = "",
    node_id: Optional[int] = None,
    levels: list[str] = Query(default=[]),
    qtypes: list[str] = Query(default=[]),
    categories: list[str] = Query(default=[]),
    usage: Optional[Literal["used", "unused"]] = None,
    sort: Literal["smart_id", "newest", "usage"] = "smart_id",
    page: int = 1,
    page_size: int = 50,
    db: Session = Depends(get_db),
):
    return svc.list_questions(
        db,
        q=q,
        node_id=node_id,
        levels=levels,
        qtypes=qtypes,
        categories=categories,
        usage=usage,
        sort=sort,
        page=page,
        page_size=page_size,
    )


@router.post("/resolve-ids", response_model=ResolveIdsOut)
def resolve_ids(data: ResolveIdsIn, db: Session = Depends(get_db)):
    return svc.resolve_ids(db, data.text)


@router.get("/{question_id}", response_model=QuestionDetail)
def get_question(question_id: int, db: Session = Depends(get_db)):
    return svc.get_detail(db, question_id)


@router.post("", response_model=QuestionDetail, status_code=201)
def create_question(data: QuestionCreate, db: Session = Depends(get_db)):
    return svc.create_question(db, data)


@router.put("/{question_id}", response_model=QuestionDetail)
def update_question(question_id: int, data: QuestionUpdate, db: Session = Depends(get_db)):
    return svc.update_question(db, question_id, data)


@router.delete("/{question_id}")
def delete_question(question_id: int, db: Session = Depends(get_db)):
    svc.delete_question(db, question_id)
    return {"ok": True}
