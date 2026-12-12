"""Read helpers over append-only snapshots. "Current" is always a query."""

from __future__ import annotations

from collections import Counter

from sqlalchemy import select
from sqlalchemy.orm import Session

from save_assistant.ingestion.positions import groups_of
from save_assistant.persistence.models import ImportBatch, Player, PlayerSnapshot, SchemaMapping
from save_assistant.persistence.repo import scoped


def latest_snapshots(
    session: Session, save_id: str, scope: str | None = None
) -> dict[str, PlayerSnapshot]:
    q = scoped(PlayerSnapshot, save_id)
    if scope:
        q = q.where(PlayerSnapshot.scope == scope)
    q = q.order_by(PlayerSnapshot.game_date, PlayerSnapshot.created_at)
    latest: dict[str, PlayerSnapshot] = {}
    for snap in session.scalars(q):
        latest[snap.player_id] = snap
    return latest


def current_squad(session: Session, save_id: str) -> dict[str, PlayerSnapshot]:
    """Players in the most recent own-squad import date.

    A player absent from the latest own-squad export is no longer treated as
    part of the squad (history is kept).
    """
    latest = latest_snapshots(session, save_id, "own_squad")
    if not latest:
        return {}
    newest = max(s.game_date for s in latest.values())
    return {pid: s for pid, s in latest.items() if s.game_date == newest}


def latest_game_date(session: Session, save_id: str):
    snap = session.scalars(
        scoped(PlayerSnapshot, save_id).order_by(PlayerSnapshot.game_date.desc())
    ).first()
    return snap.game_date if snap else None


def player_names(session: Session, save_id: str, ids) -> dict[str, str]:
    ids = list(ids)
    if not ids:
        return {}
    rows = session.scalars(scoped(Player, save_id).where(Player.id.in_(ids)))
    return {p.id: p.display_name for p in rows}


def field_meta(session: Session, save_id: str, batch_ids) -> dict[str, dict]:
    """field -> {"type", "stat_kind", "unit"} from the mappings that produced data."""
    batch_ids = list(set(batch_ids))
    if not batch_ids:
        return {}
    meta: dict[str, dict] = {}
    q = (
        select(SchemaMapping)
        .join(ImportBatch, ImportBatch.mapping_id == SchemaMapping.id)
        .where(ImportBatch.save_id == save_id, ImportBatch.id.in_(batch_ids))
    )
    for mapping in session.scalars(q):
        for col in mapping.definition["columns"]:
            meta.setdefault(
                col["field"],
                {"type": col["type"], "stat_kind": col.get("stat_kind"), "unit": col.get("unit")},
            )
    return meta


def minutes_field(meta: dict[str, dict]) -> str | None:
    found = [f for f, m in meta.items() if m.get("stat_kind") == "minutes"]
    return found[0] if len(found) == 1 else None


def groups(snapshot: PlayerSnapshot) -> list[str]:
    return groups_of(snapshot.data.get("positions"))


def own_competition(session: Session, save_id: str) -> str | None:
    squad = current_squad(session, save_id)
    comps = Counter(s.data.get("competition") for s in squad.values() if s.data.get("competition"))
    return comps.most_common(1)[0][0] if comps else None
