"""Competitive Context Engine.

Save Assistant has no league strength data. It reports observed production,
production relative to the same competition, and — only if the user has
entered ordinal competition levels — a qualitative transferability note.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from save_assistant.analytics import methodology as M
from save_assistant.analytics.metrics import per90, percentile_rank
from save_assistant.core.config import AnalyticsDefaults
from save_assistant.core.i18n import tr
from save_assistant.intelligence import snapshots as S
from save_assistant.persistence.models import CompetitionLevel, Player
from save_assistant.persistence.repo import get_owned, scoped


def levels(session: Session, save_id: str) -> dict[str, int]:
    return {c.competition: c.level for c in session.scalars(scoped(CompetitionLevel, save_id))}


def competition_context(
    session: Session, save_id: str, player_id: str, cfg: AnalyticsDefaults
) -> dict:
    player = get_owned(session, Player, save_id, player_id)
    latest = S.latest_snapshots(session, save_id)
    snap = latest.get(player_id)
    if snap is None:
        return {"player_id": player_id, "available": False, "reason": tr("No snapshots")}
    comp = snap.data.get("competition")
    groups = S.groups(snap)
    meta = S.field_meta(session, save_id, {s.batch_id for s in latest.values()})
    mins_field = S.minutes_field(meta)
    count_fields = [f for f, m in meta.items() if m.get("stat_kind") == "count"]

    def p90(s, f):
        return per90(s.data.get(f), s.data.get(mins_field) if mins_field else None).value

    def eligible(s):
        m = s.data.get(mins_field) if mins_field else None
        return m is not None and m >= cfg.reliability_low_below_minutes

    same_group = [s for s in latest.values() if set(S.groups(s)) & set(groups) and eligible(s)]
    same_comp = [s for s in same_group if comp and s.data.get("competition") == comp]
    metrics = {}
    for f in count_fields:
        v = p90(snap, f)
        metrics[f] = {
            "per90": v,
            "percentile_within_competition": percentile_rank(
                v, [p90(s, f) for s in same_comp], cfg.min_percentile_pool
            ).as_dict(),
            "percentile_all_imported": percentile_rank(
                v, [p90(s, f) for s in same_group], cfg.min_percentile_pool
            ).as_dict(),
        }
    lv = levels(session, save_id)
    own = S.own_competition(session, save_id)
    transfer = {"assessed": False, "reason": tr("Competition levels not configured for both competitions.")}
    if comp and own and comp in lv and own in lv:
        diff = lv[comp] - lv[own]
        if diff > 0:
            note = tr("Production observed in a competition you rated {diff} level(s) below your own. Strong numbers there do not establish equivalent output at your level.", diff=diff)
        elif diff < 0:
            note = tr("Production observed in a competition you rated above your own.")
        else:
            note = tr("Same level as your competition, per your configuration.")
        transfer = {"assessed": True, "level_difference": diff, "note": note, "basis": "user-defined ordinal levels"}
    return {
        "player_id": player_id,
        "name": player.display_name,
        "as_of": snap.game_date.isoformat(),
        "competition": comp,
        "own_competition": own,
        "comparison_pool": {
            "position_groups": groups,
            "same_competition_eligible": len(same_comp),
            "all_imported_eligible": len(same_group),
            "min_minutes": cfg.reliability_low_below_minutes,
        },
        "metrics": metrics,
        "transferability": transfer,
        "methodology": M.COMPETITION,
        "caveat": tr("Imported data covers only the players you exported; pools are not the full league."),
    }
