"""Scouting list: the players of the scouting imports as exported, plus the
user's own marks (target / watch / discarded).

Built around what a recruitment export really holds (staff star opinions,
value and wage ranges, status, scouting knowledge), not around match
statistics, which such exports usually lack. No composite score: values are
shown as exported; the only comparison made is with the user's own squad on
the same field (the staff's potential star opinion), per position group.
"""

from __future__ import annotations

from collections import defaultdict

from sqlalchemy.orm import Session

from save_assistant.core.errors import ValidationFailed
from save_assistant.core.i18n import tr
from save_assistant.intelligence import snapshots as S
from save_assistant.persistence.models import Player, ScoutingMark
from save_assistant.persistence.repo import get_owned, scoped

MARKS = ("target", "watch", "discarded", "none")
CURRENT_STARS = "info.coach_opinion_current_stars"
POTENTIAL_STARS = "info.coach_opinion_potential_stars"


def current_marks(session: Session, save_id: str) -> dict[str, ScoutingMark]:
    out: dict[str, ScoutingMark] = {}
    for m in session.scalars(scoped(ScoutingMark, save_id).order_by(ScoutingMark.created_at, ScoutingMark.id)):
        out[m.player_id] = m
    return out


def _mark(m: ScoutingMark | None) -> dict | None:
    if m is None or m.status == "none":
        return None
    return {"status": m.status, "note": m.note, "at": m.created_at.isoformat()}


def set_mark(session: Session, save_id: str, player_id: str, status: str, note: str | None) -> dict:
    if status not in MARKS:
        raise ValidationFailed(tr("status must be one of {options}", options=list(MARKS)))
    get_owned(session, Player, save_id, player_id)
    m = ScoutingMark(save_id=save_id, player_id=player_id, status=status, note=(note or "").strip() or None)
    session.add(m)
    session.flush()
    return {"player_id": player_id, "mark": _mark(m)}


def mark_history(session: Session, save_id: str, player_id: str) -> list[dict]:
    q = scoped(ScoutingMark, save_id).where(ScoutingMark.player_id == player_id).order_by(ScoutingMark.created_at)
    return [{"status": m.status, "note": m.note, "at": m.created_at.isoformat()} for m in session.scalars(q)]


def _stars(d: dict, field: str):
    v = d.get(field)
    return v if isinstance(v, int | float) else None


def scouting_list(session: Session, save_id: str) -> dict:
    squad = S.current_squad(session, save_id)
    scouted = {pid: s for pid, s in S.latest_snapshots(session, save_id, "scouting").items() if pid not in squad}
    names = S.player_names(session, save_id, set(scouted) | set(squad))
    marks = current_marks(session, save_id)

    # The squad side of the comparison: per group, who has which potential opinion.
    squad_groups: dict[str, list[dict]] = defaultdict(list)
    for pid, s in squad.items():
        for g in S.groups(s):
            squad_groups[g].append({"player_id": pid, "name": names[pid], "potential_stars": _stars(s.data, POTENTIAL_STARS)})
    baseline = {}
    for g, members in squad_groups.items():
        known = [m["potential_stars"] for m in members if m["potential_stars"] is not None]
        best = max(known) if known else None
        baseline[g] = {"count": len(members), "best_potential_stars": best,
                       "best_players": [m["name"] for m in members if best is not None and m["potential_stars"] == best],
                       "with_opinion": len(known)}

    rows = []
    for pid, s in scouted.items():
        d = s.data
        groups = S.groups(s)
        pot = _stars(d, POTENTIAL_STARS)
        above = [g for g in groups if pot is not None and baseline.get(g, {}).get("best_potential_stars") is not None
                 and pot > baseline[g]["best_potential_stars"]]
        empty_groups = [g for g in groups if g not in baseline]
        rows.append({
            "player_id": pid, "name": names[pid], "as_of": s.game_date.isoformat(),
            "positions": (d.get("positions") or {}).get("raw"), "position_groups": groups,
            "age": d.get("age"), "nationality": d.get("nationality"), "club": d.get("club"),
            "status": d.get("status"),
            "current_stars": _stars(d, CURRENT_STARS), "potential_stars": pot,
            "market_value": d.get("market_value"), "wage": d.get("wage"),
            "recommendation": d.get("info.recomendacao"), "knowledge": d.get("info.scout_knowledge"),
            "above_squad_best_in": above, "groups_missing_in_squad": empty_groups,
            "mark": _mark(marks.get(pid)),
        })
    rows.sort(key=lambda r: r["name"])
    return {
        "players": rows,
        "total": len(rows),
        "squad_size": len(squad),
        "squad_baseline": baseline,
        "fields_present": {
            "current_stars": any(r["current_stars"] is not None for r in rows),
            "potential_stars": any(r["potential_stars"] is not None for r in rows),
            "wage": any(r["wage"] is not None for r in rows),
            "market_value": any(r["market_value"] is not None for r in rows),
            "recommendation": any(r["recommendation"] is not None for r in rows),
            "knowledge": any(r["knowledge"] is not None for r in rows),
        },
        "notes": [
            tr("Star ratings are the staff opinion exactly as exported; the comparison with your squad uses only the potential opinion, the one present in both exports."),
            tr("No overall score: filter and sort by the columns you care about."),
        ],
    }

