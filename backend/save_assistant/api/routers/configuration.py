"""Versioned club configuration: identity, plan, squad requirements, tactics,
role profiles and competition levels."""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from save_assistant.api.deps import get_session, get_settings
from save_assistant.core.config import Settings
from save_assistant.core.errors import ValidationFailed
from save_assistant.core.i18n import tr
from save_assistant.memory import documents, monitor
from save_assistant.memory.schemas import KINDS
from save_assistant.persistence.models import CompetitionLevel, RoleProfile
from save_assistant.persistence.repo import require_save, scoped

router = APIRouter(tags=["configuration"])


class DocIn(BaseModel):
    body: dict
    change_reason: str | None = None
    game_date: date | None = None


def _kind(kind: str) -> str:
    if kind not in KINDS:
        raise ValidationFailed(tr("kind must be one of {options}", options=sorted(KINDS)))
    return kind


@router.post("/saves/{save_id}/documents/{kind}/{name}", status_code=201)
def new_version(save_id: str, kind: str, name: str, body: DocIn, session: Session = Depends(get_session),
                settings: Settings = Depends(get_settings)):
    doc = documents.create_version(session, save_id, _kind(kind), body.body, name=name,
                                   change_reason=body.change_reason, game_date=body.game_date)
    out = documents.to_dict(doc)
    if kind in monitor.MONITORED_DOCUMENT_KINDS:
        out["monitor"] = monitor.run_after_change(session, save_id, settings.analytics, settings.auto_monitor,
                                                  trigger=f"document:{kind}:v{doc.version}")
    return out


@router.get("/saves/{save_id}/documents/{kind}")
def list_names(save_id: str, kind: str, session: Session = Depends(get_session)):
    require_save(session, save_id)
    return documents.names(session, save_id, _kind(kind))


@router.get("/saves/{save_id}/documents/{kind}/{name}")
def get_current(save_id: str, kind: str, name: str, session: Session = Depends(get_session)):
    return documents.to_dict(documents.require_current(session, save_id, _kind(kind), name))


@router.get("/saves/{save_id}/documents/{kind}/{name}/history")
def get_history(save_id: str, kind: str, name: str, session: Session = Depends(get_session)):
    require_save(session, save_id)
    return [documents.to_dict(d) for d in documents.history(session, save_id, _kind(kind), name)]


class RoleProfileIn(BaseModel):
    role: str
    attributes: dict[str, float] = Field(description="attr.<name> -> positive weight")
    description: str | None = None


@router.post("/saves/{save_id}/role-profiles", status_code=201)
def create_role_profile(save_id: str, body: RoleProfileIn, session: Session = Depends(get_session)):
    require_save(session, save_id)
    if not body.attributes or any(not k.startswith("attr.") or v <= 0 for k, v in body.attributes.items()):
        raise ValidationFailed(tr("attributes must be attr.<name> keys with positive weights"))
    current = session.scalar(select(func.max(RoleProfile.version)).where(
        RoleProfile.save_id == save_id, RoleProfile.role == body.role))
    p = RoleProfile(save_id=save_id, role=body.role, version=(current or 0) + 1,
                    attributes=body.attributes, description=body.description)
    session.add(p)
    session.flush()
    return {"id": p.id, "role": p.role, "version": p.version, "attributes": p.attributes}


@router.get("/saves/{save_id}/role-profiles")
def list_role_profiles(save_id: str, session: Session = Depends(get_session)):
    require_save(session, save_id)
    return [{"id": p.id, "role": p.role, "version": p.version, "attributes": p.attributes,
             "description": p.description}
            for p in session.scalars(scoped(RoleProfile, save_id).order_by(RoleProfile.role, RoleProfile.version))]


class LevelIn(BaseModel):
    competition: str
    level: int = Field(ge=1)
    note: str | None = None


@router.put("/saves/{save_id}/competition-levels")
def set_level(save_id: str, body: LevelIn, session: Session = Depends(get_session)):
    require_save(session, save_id)
    row = session.scalars(scoped(CompetitionLevel, save_id).where(
        CompetitionLevel.competition == body.competition)).first()
    if row is None:
        row = CompetitionLevel(save_id=save_id, **body.model_dump())
        session.add(row)
    else:
        row.level, row.note = body.level, body.note
    session.flush()
    return {"competition": row.competition, "level": row.level, "note": row.note}


@router.get("/saves/{save_id}/competition-levels")
def list_levels(save_id: str, session: Session = Depends(get_session)):
    require_save(session, save_id)
    return [{"competition": c.competition, "level": c.level, "note": c.note}
            for c in session.scalars(scoped(CompetitionLevel, save_id).order_by(CompetitionLevel.level))]
