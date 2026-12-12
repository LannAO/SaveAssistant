"""Append-only versioned documents. A change creates a new version."""

from __future__ import annotations

from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from save_assistant.core.errors import NotFound, ValidationFailed
from save_assistant.core.i18n import tr
from save_assistant.memory.schemas import KINDS
from save_assistant.persistence.models import VersionedDocument
from save_assistant.persistence.repo import require_save, scoped


def _validate(kind: str, body: dict) -> dict:
    if kind not in KINDS:
        raise ValidationFailed(tr("Unknown document kind '{kind}'", kind=kind))
    try:
        return KINDS[kind].model_validate(body).model_dump(mode="json")
    except Exception as exc:  # pydantic.ValidationError
        raise ValidationFailed(str(exc)) from exc


def create_version(
    session: Session,
    save_id: str,
    kind: str,
    body: dict,
    *,
    name: str = "default",
    change_reason: str | None = None,
    author: str = "user",
    game_date: date | None = None,
) -> VersionedDocument:
    require_save(session, save_id)
    clean = _validate(kind, body)
    current = session.scalar(
        select(func.max(VersionedDocument.version)).where(
            VersionedDocument.save_id == save_id,
            VersionedDocument.kind == kind,
            VersionedDocument.name == name,
        )
    )
    doc = VersionedDocument(
        save_id=save_id, kind=kind, name=name, version=(current or 0) + 1, body=clean,
        change_reason=change_reason, author=author, game_date=game_date,
    )
    session.add(doc)
    session.flush()
    return doc


def current(session: Session, save_id: str, kind: str, name: str = "default") -> VersionedDocument | None:
    return session.scalars(
        scoped(VersionedDocument, save_id)
        .where(VersionedDocument.kind == kind, VersionedDocument.name == name)
        .order_by(VersionedDocument.version.desc())
    ).first()


def require_current(session: Session, save_id: str, kind: str, name: str = "default") -> VersionedDocument:
    doc = current(session, save_id, kind, name)
    if doc is None:
        raise NotFound(tr("No {kind} '{name}' recorded for this save", kind=kind, name=name))
    return doc


def history(session: Session, save_id: str, kind: str, name: str = "default") -> list[VersionedDocument]:
    return list(
        session.scalars(
            scoped(VersionedDocument, save_id)
            .where(VersionedDocument.kind == kind, VersionedDocument.name == name)
            .order_by(VersionedDocument.version)
        )
    )


def names(session: Session, save_id: str, kind: str) -> list[str]:
    rows = session.scalars(
        select(VersionedDocument.name)
        .where(VersionedDocument.save_id == save_id, VersionedDocument.kind == kind)
        .distinct()
    )
    return sorted(rows)


def to_dict(doc: VersionedDocument | None) -> dict | None:
    if doc is None:
        return None
    return {
        "id": doc.id,
        "kind": doc.kind,
        "name": doc.name,
        "version": doc.version,
        "body": doc.body,
        "change_reason": doc.change_reason,
        "author": doc.author,
        "game_date": doc.game_date.isoformat() if doc.game_date else None,
        "created_at": doc.created_at.isoformat(),
    }
