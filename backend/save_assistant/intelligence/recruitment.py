"""Recruitment Intelligence: candidates evaluated against a squad need.

No composite ranking. Candidates are filtered by explicit criteria, and each
is compared metric-by-metric with the current squad players in the same
position group. Sorting is only by a metric the user names.
"""

from __future__ import annotations

from statistics import median

from sqlalchemy.orm import Session

from save_assistant.analytics.bounds import against_max
from save_assistant.core.config import AnalyticsDefaults
from save_assistant.core.errors import ValidationFailed
from save_assistant.core.i18n import tr
from save_assistant.intelligence import snapshots as S
from save_assistant.intelligence.squad import performance_table


def candidates(
    session: Session,
    save_id: str,
    cfg: AnalyticsDefaults,
    *,
    group: str,
    max_age: int | None = None,
    max_wage: float | None = None,
    max_value: float | None = None,
    competition: str | None = None,
    metrics: list[str] | None = None,
    sort_by: str | None = None,
    limit: int = 25,
) -> dict:
    table = performance_table(session, save_id, cfg, group=group, pool_scope="all", metrics=metrics)
    squad = S.current_squad(session, save_id)
    latest = S.latest_snapshots(session, save_id)
    squad_rows = [r for r in table["rows"] if r["player_id"] in squad]
    cand_rows = [r for r in table["rows"] if r["player_id"] not in squad and r["scope"] == "scouting"]
    excluded = []
    kept = []
    for r in cand_rows:
        d = latest[r["player_id"]].data
        reasons = []
        notes = []
        if max_age is not None and (d.get("age") is None or d["age"] > max_age):
            reasons.append(tr("age above limit or unknown"))
        for fld, limit, label in (("wage", max_wage, tr("wage")), ("market_value", max_value, tr("value"))):
            if limit is None:
                continue
            verdict = against_max(d.get(fld), limit)
            if verdict in ("above", "unknown"):
                reasons.append(tr("{label} above limit or unknown", label=label))
            elif verdict == "crosses":
                notes.append(tr("{label} range crosses the limit", label=label))
        if competition and d.get("competition") != competition:
            reasons.append(tr("different competition"))
        if reasons:
            excluded.append({"name": r["name"], "reasons": reasons})
            continue
        r = dict(r, age=d.get("age"), wage=d.get("wage"), market_value=d.get("market_value"),
                 contract_expiry=d.get("contract_expiry"), status=d.get("status"),
                 nationality=d.get("nationality"), filter_notes=notes,
                 # Informational export columns (e.g. scouting knowledge, staff
                 # opinions), passed through exactly as imported; never scored.
                 info={k: v for k, v in d.items() if k.startswith("info.")})
        kept.append(r)
    baseline = {}
    for f in table["metrics"]:
        vals = [r["metrics"][f]["value"] for r in squad_rows
                if r["metrics"][f]["value"] is not None and r["sample"]["band"] != "low"]
        baseline[f] = {"squad_players": len(vals), "best": max(vals) if vals else None,
                       "median": median(vals) if vals else None}
    for r in kept:
        r["vs_squad"] = {}
        for f in table["metrics"]:
            v, b = r["metrics"][f]["value"], baseline[f]
            if v is None or b["median"] is None:
                r["vs_squad"][f] = None
            else:
                r["vs_squad"][f] = {"above_squad_median": v > b["median"],
                                    "above_squad_best": b["best"] is not None and v > b["best"]}
    if sort_by:
        if sort_by not in table["metrics"]:
            raise ValidationFailed(tr("sort_by must be one of {options}", options=table["metrics"]))
        kept.sort(key=lambda r: (r["metrics"][sort_by]["value"] is None, -(r["metrics"][sort_by]["value"] or 0)))
    else:
        kept.sort(key=lambda r: r["name"])
    return {
        "group": group,
        "filters": {"max_age": max_age, "max_wage": max_wage, "max_value": max_value, "competition": competition},
        "squad_baseline": baseline,
        "candidates": kept[:limit],
        "candidates_total": len(kept),
        "excluded": excluded,
        "caveats": table["caveats"] + [
            tr("Candidates come only from scouting imports. Use competition context before treating production in another league as equivalent."),
        ],
        "methodology": table["methodology"],
    }
