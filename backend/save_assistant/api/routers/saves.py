from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from save_assistant.api.deps import get_session
from save_assistant.persistence.models import Save
from save_assistant.persistence.repo import require_save

router = APIRouter(tags=["saves"])


class SaveIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    club_name: str | None = None
    notes: str | None = None


def _out(s: Save) -> dict:
    return {"id": s.id, "name": s.name, "club_name": s.club_name, "notes": s.notes,
            "created_at": s.created_at.isoformat()}


@router.post("/saves", status_code=201)
def create_save(body: SaveIn, session: Session = Depends(get_session)):
    s = Save(**body.model_dump())
    session.add(s)
    session.flush()
    return _out(s)


@router.get("/saves")
def list_saves(session: Session = Depends(get_session)):
    return [_out(s) for s in session.scalars(select(Save).order_by(Save.created_at))]


@router.get("/saves/{save_id}")
def get_save(save_id: str, session: Session = Depends(get_session)):
    return _out(require_save(session, save_id))


@router.patch("/saves/{save_id}")
def update_save(save_id: str, body: SaveIn, session: Session = Depends(get_session)):
    s = require_save(session, save_id)
    for k, v in body.model_dump().items():
        setattr(s, k, v)
    return _out(s)
