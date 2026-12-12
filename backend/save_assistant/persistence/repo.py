"""Save-scoped data access helpers. There is deliberately no unscoped getter."""

from __future__ import annotations

from typing import TypeVar

from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from save_assistant.core.errors import NotFound
from save_assistant.core.i18n import tr
from save_assistant.persistence.models import Save

T = TypeVar("T")


def require_save(session: Session, save_id: str) -> Save:
    save = session.get(Save, save_id)
    if save is None:
        raise NotFound(tr("Save {id} not found", id=save_id))
    return save


def scoped(model: type[T], save_id: str) -> Select:
    if not save_id:
        raise ValueError("save_id is required")
    return select(model).where(model.save_id == save_id)  # type: ignore[attr-defined]


def get_owned(session: Session, model: type[T], save_id: str, obj_id: str) -> T:
    obj = session.scalars(scoped(model, save_id).where(model.id == obj_id)).first()  # type: ignore[attr-defined]
    if obj is None:
        raise NotFound(tr("{kind} {id} not found in this save", kind=model.__name__, id=obj_id))
    return obj
