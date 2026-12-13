"""Squad Intelligence, Performance Analytics and Squad Economics services.

All numbers come from snapshots through analytics functions; every response
carries ``as_of``, ``methodology`` and the snapshot ids it used.
"""

from __future__ import annotations

from collections import Counter, defaultdict

from sqlalchemy.orm import Session

from save_assistant.analytics import methodology as M
from save_assistant.analytics.bounds import bounds, is_range
from save_assistant.analytics.metrics import (
    age_on,
    days_between,
    describe,
    per90,
    percentile_rank,
    reliability_band,
)
from save_assistant.core.config import AnalyticsDefaults
from save_assistant.core.errors import ValidationFailed
from save_assistant.core.i18n import tr
from save_assistant.intelligence import snapshots as S
from save_assistant.persistence.models import PlayerSnapshot


def _age(snap: PlayerSnapshot) -> int | None:
    if snap.data.get("age") is not None:
        return snap.data["age"]
    return age_on(snap.data.get("date_of_birth"), snap.game_date.isoformat())


def _row(snap: PlayerSnapshot, name: str, mins_field: str | None, cfg: AnalyticsDefaults) -> dict:
    d = snap.data
    minutes = d.get(mins_field) if mins_field else None
    return {
        "player_id": snap.player_id,
        "name": name,
        "snapshot_id": snap.id,
        "as_of": snap.game_date.isoformat(),
        "club": d.get("club"),
        "competition": d.get("competition"),
        "positions": (d.get("positions") or {}).get("raw"),
        "position_groups": S.groups(snap),
        "age": _age(snap),
        "wage": d.get("wage"),
        "market_value": d.get("market_value"),
        "contract_expiry": d.get("contract_expiry"),
        "days_to_contract_expiry": days_between(snap.game_date.isoformat(), d.get("contract_expiry")),
        "minutes": minutes,
        "nationality": d.get("nationality"),
        "status": d.get("status"),
        "date_of_birth": d.get("date_of_birth"),
        # Every attribute, informational column and statistic as exported
        # (statistics are raw totals or rates, never re-normalised here).
        "fields": {k: v for k, v in d.items() if k.startswith(("attr.", "info.", "stat."))},
        "sample": reliability_band(
            minutes, cfg.reliability_low_below_minutes, cfg.reliability_high_from_minutes
        ),
    }


def squad_overview(session: Session, save_id: str, cfg: AnalyticsDefaults) -> dict:
    squad = S.current_squad(session, save_id)
    if not squad:
        return {"players": [], "summary": {"count": 0}, "note": tr("No own-squad import yet.")}
    names = S.player_names(session, save_id, squad)
    meta = S.field_meta(session, save_id, {s.batch_id for s in squad.values()})
    mins = S.minutes_field(meta)
    rows = sorted(
        (_row(s, names[pid], mins, cfg) for pid, s in squad.items()), key=lambda r: r["name"]
    )
    field_coverage = Counter()
    for s in squad.values():
        for k, v in s.data.items():
            if v is not None:
                field_coverage[k] += 1
    by_group = Counter(g for r in rows for g in r["position_groups"])
    ages = [r["age"] for r in rows]
    return {
        "as_of": rows[0]["as_of"],
        "players": rows,
        "summary": {
            "count": len(rows),
            "players_per_position_group": dict(by_group),
            "players_without_parsed_positions": sum(1 for r in rows if not r["position_groups"]),
            "age": describe(ages),
            "minutes_field": mins,
            "field_coverage": dict(field_coverage),
        },
        "methodology": {"squad": M.SQUAD, "reliability": M.RELIABILITY},
    }


def field_labels(session: Session, save_id: str) -> dict[str, str]:
    import re

    from sqlalchemy import select

    from save_assistant.persistence.models import ImportBatch, SchemaMapping

    q = (select(SchemaMapping).join(ImportBatch, ImportBatch.mapping_id == SchemaMapping.id)
         .where(ImportBatch.save_id == save_id).order_by(ImportBatch.created_at.desc()))
    labels: dict[str, str] = {}
    for mapping in session.scalars(q):
        for col in mapping.definition["columns"]:
            text = re.sub(r"^\[\d+\]\s*", "", col["header"])
            labels.setdefault(col["field"], text)
    return labels


def positional_depth(session: Session, save_id: str, requirements: dict | None) -> dict:
    squad = S.current_squad(session, save_id)
    names = S.player_names(session, save_id, squad)
    members: dict[str, list[dict]] = defaultdict(list)
    for pid, s in squad.items():
        for g in S.groups(s):
            members[g].append({"player_id": pid, "name": names[pid]})
    mins = (requirements or {}).get("min_players_per_group", {})
    shortages = []
    for group, minimum in mins.items():
        have = len(members.get(group, []))
        if have < minimum:
            shortages.append({"group": group, "have": have, "required": minimum})
    return {
        "groups": {g: {"count": len(v), "players": v} for g, v in sorted(members.items())},
        "requirements_configured": bool(mins),
        "shortages": shortages,
        "note": (
            tr("Shortages are judged only against the squad requirements you configured.")
            if mins
            else tr("No squad requirements configured: counts shown without judgement.")
        ),
        "methodology": M.SQUAD,
    }


def contract_watch(session: Session, save_id: str, window_days: int) -> dict:
    squad = S.current_squad(session, save_id)
    names = S.player_names(session, save_id, squad)
    out, unknown, past = [], [], []
    for pid, s in squad.items():
        days = days_between(s.game_date.isoformat(), s.data.get("contract_expiry"))
        if days is None:
            unknown.append(names[pid])
        elif days < 0:
            # A contract that ended before the export date is a data inconsistency
            # (wrong mapping, wrong in-game date, or stale column), not "expiring".
            past.append({"player_id": pid, "name": names[pid], "contract_expiry": s.data.get("contract_expiry"),
                         "as_of": s.game_date.isoformat(), "days_past": -days})
        elif days <= window_days:
            out.append(
                {
                    "player_id": pid,
                    "name": names[pid],
                    "contract_expiry": s.data.get("contract_expiry"),
                    "days_remaining": days,
                    "as_of": s.game_date.isoformat(),
                }
            )
    out.sort(key=lambda r: r["days_remaining"])
    return {
        "window_days": window_days,
        "expiring": out,
        "contract_expiry_unknown_for": sorted(unknown),
        "expiry_before_export_date": past,
    }


def wage_structure(session: Session, save_id: str) -> dict:
    squad = S.current_squad(session, save_id)
    if not squad:
        return {"available": False, "reason": tr("No own-squad import yet.")}
    names = S.player_names(session, save_id, squad)
    meta = S.field_meta(session, save_id, {s.batch_id for s in squad.values()})
    wages = {pid: s.data.get("wage") for pid, s in squad.items()}
    if any(is_range(w) for w in wages.values()):
        ranged = {pid: bounds(w) for pid, w in wages.items() if w is not None}
        return {
            "available": False,
            "reason": tr("Some wages in the current squad data are ranges (estimates); shares and totals would need a single value, which the export does not give."),
            "unit": (meta.get("wage") or {}).get("unit"),
            "total_min": sum(b[0] for b in ranged.values()),
            "total_max": sum(b[1] for b in ranged.values()),
            "players_missing_wage": sorted(names[p] for p, w in wages.items() if w is None),
            "methodology": M.FINANCE,
        }
    wages = {pid: (bounds(w)[0] if w is not None else None) for pid, w in wages.items()}
    known = {pid: w for pid, w in wages.items() if w is not None}
    if not known:
        return {"available": False, "reason": tr("No wage values in the current squad data.")}
    total = sum(known.values())
    ranked = sorted(known.items(), key=lambda kv: -kv[1])
    per_group: dict[str, float] = defaultdict(float)
    for pid, w in known.items():
        gs = S.groups(squad[pid]) or ["unknown"]
        for g in gs:
            per_group[g] += w / len(gs)  # split evenly across listed groups (documented)

    def top_share(n):
        return round(100 * sum(w for _, w in ranked[:n]) / total, 1) if total else None

    return {
        "available": True,
        "unit": (meta.get("wage") or {}).get("unit"),
        "total": total,
        "players_with_wage": len(known),
        "players_missing_wage": sorted(names[p] for p, w in wages.items() if w is None),
        "distribution": describe(list(known.values())),
        "top_3_share_pct": top_share(3),
        "top_5_share_pct": top_share(5),
        "by_player": [
            {"player_id": p, "name": names[p], "wage": w, "share_pct": round(100 * w / total, 1)}
            for p, w in ranked
        ],
        "by_position_group": {g: round(v, 2) for g, v in sorted(per_group.items())},
        "methodology": M.FINANCE,
        "notes": [
            tr("A player listed in several position groups has their wage split evenly across them."),
            tr("Wage unit is as declared in the import mapping; no conversion is applied."),
        ],
    }


def performance_table(
    session: Session,
    save_id: str,
    cfg: AnalyticsDefaults,
    *,
    group: str,
    pool_scope: str = "all",
    metrics: list[str] | None = None,
) -> dict:
    """Per-90 / rate metrics and percentiles for one position group.

    Pool: latest snapshot of every player listing ``group``, in the chosen
    scope (own_squad | scouting | all). Percentiles are computed only among
    players whose minutes band is not 'low'; low-sample players are shown with
    values but no percentile.
    """
    if pool_scope not in {"own_squad", "scouting", "all"}:
        raise ValidationFailed(tr("pool_scope must be own_squad, scouting or all"))
    if pool_scope == "own_squad":
        snaps = S.current_squad(session, save_id)
    else:
        snaps = S.latest_snapshots(session, save_id, None if pool_scope == "all" else pool_scope)
    snaps = {pid: s for pid, s in snaps.items() if group in S.groups(s)}
    meta = S.field_meta(session, save_id, {s.batch_id for s in snaps.values()})
    mins_field = S.minutes_field(meta)
    stat_fields = [f for f, m in meta.items() if f.startswith("stat.") and m["stat_kind"] in ("count", "rate", "rating")]
    if metrics:
        unknown = [m for m in metrics if m not in stat_fields]
        if unknown:
            raise ValidationFailed(tr("Unknown or non-comparable metrics: {metrics}", metrics=unknown))
        stat_fields = metrics
    names = S.player_names(session, save_id, snaps)
    rows = []
    for pid, s in snaps.items():
        minutes = s.data.get(mins_field) if mins_field else None
        band = reliability_band(
            minutes, cfg.reliability_low_below_minutes, cfg.reliability_high_from_minutes
        )
        values = {}
        for f in stat_fields:
            raw = s.data.get(f)
            if meta[f]["stat_kind"] == "count":
                values[f] = {"raw": raw, **per90(raw, minutes).as_dict(), "basis": "per90"}
            else:
                values[f] = {"raw": raw, "value": raw, "reason": None if raw is not None else tr("statistic missing"), "basis": "as_exported"}
        rows.append(
            {
                "player_id": pid,
                "name": names[pid],
                "scope": s.scope,
                "competition": s.data.get("competition"),
                "club": s.data.get("club"),
                "as_of": s.game_date.isoformat(),
                "snapshot_id": s.id,
                "minutes": minutes,
                "sample": band,
                "metrics": values,
            }
        )
    eligible = [r for r in rows if r["sample"]["band"] in ("moderate", "high")]
    for f in stat_fields:
        pool = [r["metrics"][f]["value"] for r in eligible]
        for r in rows:
            if r["sample"]["band"] not in ("moderate", "high"):
                r["metrics"][f]["percentile"] = None
                r["metrics"][f]["percentile_reason"] = "sample too small or minutes unknown"
            else:
                pc = percentile_rank(r["metrics"][f]["value"], pool, cfg.min_percentile_pool)
                r["metrics"][f]["percentile"] = pc.value
                r["metrics"][f]["percentile_reason"] = pc.reason
    competitions = sorted({r["competition"] for r in rows if r["competition"]})
    caveats = []
    if len(competitions) > 1:
        caveats.append(
            tr("The pool mixes competitions; percentiles compare raw production across different competitive levels and are not adjusted for league strength.")
        )
    if mins_field is None:
        caveats.append(tr("No unique minutes field in the mappings; per-90 values are unavailable."))
    return {
        "group": group,
        "pool_scope": pool_scope,
        "pool_size": len(rows),
        "percentile_pool_size": len(eligible),
        "metrics": stat_fields,
        "minutes_field": mins_field,
        "competitions_in_pool": competitions,
        "rows": sorted(rows, key=lambda r: r["name"]),
        "caveats": caveats,
        "methodology": {"per90": M.PER90, "percentile": M.PERCENTILE, "reliability": M.RELIABILITY},
    }
