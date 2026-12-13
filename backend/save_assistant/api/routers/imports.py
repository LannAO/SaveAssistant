from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, File, Form, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session

from save_assistant.api.deps import get_session, get_settings
from save_assistant.core.config import Settings
from save_assistant.core.errors import ValidationFailed
from save_assistant.core.i18n import tr
from save_assistant.ingestion import service
from save_assistant.memory import monitor
from save_assistant.persistence.models import IdentityReview, ImportBatch
from save_assistant.persistence.repo import get_owned, require_save, scoped

router = APIRouter(tags=["imports"])


def _batch(b: ImportBatch, duplicate: bool = False) -> dict:
    return {
        "id": b.id, "filename": b.filename, "sha256": b.sha256, "size_bytes": b.size_bytes,
        "encoding": b.encoding, "delimiter": b.delimiter, "header": b.header,
        "row_count": b.row_count, "scope": b.scope, "label": b.label,
        "game_date": b.game_date.isoformat() if b.game_date else None, "status": b.status,
        "mapping_id": b.mapping_id, "report": b.report, "duplicate_of_existing": duplicate,
        "created_at": b.created_at.isoformat(),
        "imported_at": b.imported_at.isoformat() if b.imported_at else None,
    }


@router.post("/saves/{save_id}/imports", status_code=201)
async def upload(
    save_id: str,
    file: UploadFile = File(...),
    scope: str = Form(...),
    label: str | None = Form(None),
    game_date: date | None = Form(None),
    encoding: str | None = Form(None),
    delimiter: str | None = Form(None),
    session: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
):
    content = await file.read(settings.max_upload_bytes + 1)
    batch, dup = service.receive(
        session, save_id, filename=file.filename or "upload.csv", content=content, scope=scope,
        max_bytes=settings.max_upload_bytes, label=label, game_date=game_date,
        encoding=encoding, delimiter=delimiter,
    )
    return _batch(batch, dup)


@router.post("/saves/{save_id}/imports/quick", status_code=201)
async def quick_import(
    save_id: str,
    file: UploadFile = File(...),
    game_date: date = Form(...),
    scope: str | None = Form(None),
    session: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
):
    """Upload and, when the format is recognised, import in one step."""
    content = await file.read(settings.max_upload_bytes + 1)
    batch, dup = service.quick_import(
        session, save_id, filename=file.filename or "upload.csv", content=content,
        max_bytes=settings.max_upload_bytes, game_date=game_date, scope=scope or None,
    )
    out = _batch(batch, dup)
    if batch.status == "imported" and not dup:
        out["monitor"] = monitor.run_after_change(
            session, save_id, settings.analytics, settings.auto_monitor, trigger=f"import:{batch.id}")
    return out


@router.get("/saves/{save_id}/imports")
def list_imports(save_id: str, session: Session = Depends(get_session)):
    require_save(session, save_id)
    q = scoped(ImportBatch, save_id).order_by(ImportBatch.created_at.desc())
    return [_batch(b) for b in session.scalars(q)]


@router.get("/saves/{save_id}/imports/{batch_id}")
def get_import(save_id: str, batch_id: str, session: Session = Depends(get_session)):
    b = get_owned(session, ImportBatch, save_id, batch_id)
    return {**_batch(b), "profile": b.profile}


@router.get("/saves/{save_id}/imports/{batch_id}/issues")
def get_issues(save_id: str, batch_id: str, session: Session = Depends(get_session)):
    return [
        {"row_number": i.row_number, "column": i.column, "severity": i.severity, "code": i.code,
         "message": i.message, "raw_value": i.raw_value}
        for i in service.issues_for(session, save_id, batch_id)
    ]


class ApplyIn(BaseModel):
    mapping_id: str | None = None
    game_date: date | None = None


@router.post("/saves/{save_id}/imports/{batch_id}/apply")
def apply_import(save_id: str, batch_id: str, body: ApplyIn, session: Session = Depends(get_session),
                 settings: Settings = Depends(get_settings)):
    b = service.apply(session, save_id, batch_id, mapping_id=body.mapping_id, game_date=body.game_date)
    out = _batch(b)
    out["monitor"] = monitor.run_after_change(
        session, save_id, settings.analytics, settings.auto_monitor and b.status == "imported",
        trigger=f"import:{b.id}")
    return out


# ------------------------------------------------------------------ mappings


@router.post("/mappings", status_code=201)
def create_mapping(definition: dict, session: Session = Depends(get_session)):
    m = service.create_mapping(session, definition)
    return {"id": m.id, "name": m.name, "version": m.version}


@router.get("/mappings")
def list_mappings(session: Session = Depends(get_session)):
    return [
        {"id": m.id, "name": m.name, "version": m.version, "description": m.description,
         "is_active": m.is_active, "definition": m.definition}
        for m in service.list_mappings(session)
    ]


# ------------------------------------------------------------ identity review


@router.get("/saves/{save_id}/identity-reviews")
def list_reviews(save_id: str, status: str = "open", session: Session = Depends(get_session)):
    require_save(session, save_id)
    q = scoped(IdentityReview, save_id).where(IdentityReview.status == status)
    return [
        {"id": r.id, "batch_id": r.batch_id, "row_number": r.row_number, "reason": r.reason,
         "observed": r.observed, "candidate_player_ids": r.candidate_player_ids,
         "status": r.status, "resolution": r.resolution, "resolved_player_id": r.resolved_player_id}
        for r in session.scalars(q)
    ]


class ResolveIn(BaseModel):
    player_id: str | None = None
    create_new: bool = False


@router.post("/saves/{save_id}/identity-reviews/{review_id}/resolve")
def resolve_review(save_id: str, review_id: str, body: ResolveIn, session: Session = Depends(get_session),
                   settings: Settings = Depends(get_settings)):
    if body.player_id is None and not body.create_new:
        raise ValidationFailed(tr("Give player_id or create_new=true"))
    r = service.resolve_review(session, save_id, review_id, player_id=body.player_id, create_new=body.create_new)
    summary = monitor.run_after_change(session, save_id, settings.analytics, settings.auto_monitor,
                                       trigger=f"identity_review:{r.id}")
    return {"id": r.id, "status": r.status, "resolution": r.resolution, "player_id": r.resolved_player_id,
            "monitor": summary}
