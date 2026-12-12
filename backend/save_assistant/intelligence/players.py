"""Player profile, history, development and comparison."""

from __future__ import annotations

from sqlalchemy.orm import Session

from save_assistant.analytics import methodology as M
from save_assistant.analytics.development import snapshot_delta
from save_assistant.analytics.metrics import per90, reliability_band
from save_assistant.core.config import AnalyticsDefaults
from save_assistant.core.errors import ValidationFailed
from save_assistant.core.i18n import tr
from save_assistant.intelligence import snapshots as S
from save_assistant.persistence.models import Player, PlayerSnapshot
from save_assistant.persistence.repo import get_owned, scoped


def _snaps(session: Session, save_id: str, player_id: str) -> list[PlayerSnapshot]:
    return list(
        session.scalars(
            scoped(PlayerSnapshot, save_id)
            .where(PlayerSnapshot.player_id == player_id)
            .order_by(PlayerSnapshot.game_date, PlayerSnapshot.created_at)
        )
    )


def list_players(session: Session, save_id: str, query: str | None = None) -> list[dict]:
    latest = S.latest_snapshots(session, save_id)
    squad = S.current_squad(session, save_id)
    q = scoped(Player, save_id).order_by(Player.display_name)
    out = []
    for p in session.scalars(q):
        if query and query.casefold() not in p.display_name.casefold():
            continue
        s = latest.get(p.id)
        out.append(
            {
                "player_id": p.id,
                "name": p.display_name,
                "in_current_squad": p.id in squad,
                "latest_scope": s.scope if s else None,
                "latest_as_of": s.game_date.isoformat() if s else None,
                "club": s.data.get("club") if s else None,
                "positions": (s.data.get("positions") or {}).get("raw") if s else None,
            }
        )
    return out


def _per90_block(snap: PlayerSnapshot, meta: dict, cfg: AnalyticsDefaults) -> dict:
    mins_field = S.minutes_field(meta)
    minutes = snap.data.get(mins_field) if mins_field else None
    out = {}
    for f, m in meta.items():
        if f.startswith("stat.") and m.get("stat_kind") == "count":
            out[f] = {"raw": snap.data.get(f), **per90(snap.data.get(f), minutes).as_dict()}
    return {
        "minutes_field": mins_field,
        "minutes": minutes,
        "sample": reliability_band(
            minutes, cfg.reliability_low_below_minutes, cfg.reliability_high_from_minutes
        ),
        "per90": out,
    }


def player_profile(session: Session, save_id: str, player_id: str, cfg: AnalyticsDefaults) -> dict:
    player = get_owned(session, Player, save_id, player_id)
    snaps = _snaps(session, save_id, player_id)
    if not snaps:
        return {"player_id": player.id, "name": player.display_name, "snapshots": []}
    latest = snaps[-1]
    meta = S.field_meta(session, save_id, {s.batch_id for s in snaps})
    squad = S.current_squad(session, save_id)
    development = None
    attr_snaps = [s for s in snaps if any(k.startswith("attr.") for k in s.data)]
    if len(attr_snaps) >= 2:
        development = {
            "from": attr_snaps[0].game_date.isoformat(),
            "to": attr_snaps[-1].game_date.isoformat(),
            **snapshot_delta(attr_snaps[0].data, attr_snaps[-1].data),
            "methodology": M.DEVELOPMENT,
        }
    return {
        "player_id": player.id,
        "name": player.display_name,
        "in_current_squad": player_id in squad,
        "latest": {
            "snapshot_id": latest.id,
            "as_of": latest.game_date.isoformat(),
            "scope": latest.scope,
            "data": latest.data,
            "position_groups": S.groups(latest),
        },
        "performance": _per90_block(latest, meta, cfg),
        "development": development
        or {"note": tr("Fewer than two snapshots with attributes; no development observed yet.")},
        "history": [
            {
                "snapshot_id": s.id,
                "as_of": s.game_date.isoformat(),
                "scope": s.scope,
                "batch_id": s.batch_id,
                "club": s.data.get("club"),
                "competition": s.data.get("competition"),
                "minutes": s.data.get(S.minutes_field(meta)) if S.minutes_field(meta) else None,
            }
            for s in snaps
        ],
        "field_meta": meta,
        "methodology": {"per90": M.PER90, "development": M.DEVELOPMENT},
    }


def compare_players(
    session: Session, save_id: str, player_ids: list[str], cfg: AnalyticsDefaults,
    fields: list[str] | None = None,
) -> dict:
    if len(player_ids) < 2:
        raise ValidationFailed(tr("Compare needs at least two players"))
    latest = S.latest_snapshots(session, save_id)
    rows = []
    for pid in player_ids:
        player = get_owned(session, Player, save_id, pid)
        snap = latest.get(pid)
        if snap is None:
            rows.append({"player_id": pid, "name": player.display_name, "available": False})
            continue
        meta = S.field_meta(session, save_id, [snap.batch_id])
        chosen = fields or sorted(k for k in snap.data if k.startswith(("attr.", "stat.")))
        rows.append(
            {
                "player_id": pid,
                "name": player.display_name,
                "available": True,
                "as_of": snap.game_date.isoformat(),
                "scope": snap.scope,
                "club": snap.data.get("club"),
                "competition": snap.data.get("competition"),
                "age": snap.data.get("age"),
                "values": {f: snap.data.get(f) for f in chosen},
                "performance": _per90_block(snap, meta, cfg),
            }
        )
    comps = {r.get("competition") for r in rows if r.get("available")}
    dates = {r.get("as_of") for r in rows if r.get("available")}
    caveats = []
    if len(comps) > 1:
        caveats.append(tr("Players produced their statistics in different competitions."))
    if len(dates) > 1:
        caveats.append(tr("Snapshots are from different in-game dates."))
    return {"players": rows, "caveats": caveats}
