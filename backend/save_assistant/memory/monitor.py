"""Proactive monitoring: turns deterministic findings into priorities.

Only evidence-backed findings; identical evidence is never re-raised, and a
dismissed priority is not recreated unless its evidence changes.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from save_assistant.core.config import AnalyticsDefaults
from save_assistant.core.i18n import tr
from save_assistant.intelligence import squad as SQ
from save_assistant.memory import documents, priorities
from save_assistant.memory.consistency import check_plan


def run(session: Session, save_id: str, cfg: AnalyticsDefaults) -> dict:
    actions = []
    watch = SQ.contract_watch(session, save_id, cfg.contract_watch_days)
    for p in watch["expiring"]:
        sev = "high" if p["days_remaining"] <= cfg.contract_urgent_days else "medium"
        pr, act = priorities.upsert_from_monitor(
            session, save_id, dedupe_key=f"contract:{p['player_id']}",
            title=tr("Contract of {name} ends {date}", name=p["name"], date=p["contract_expiry"]), category="contract",
            severity=sev, evidence={"contract_watch": p, "window_days": cfg.contract_watch_days},
            diagnosis=tr("{days} in-game days remain on the contract (as of {as_of}).", days=p["days_remaining"], as_of=p["as_of"]),
        )
        actions.append({"priority_id": pr.id, "action": act, "key": pr.dedupe_key})
    for p in watch["expiry_before_export_date"]:
        pr, act = priorities.upsert_from_monitor(
            session, save_id, dedupe_key=f"data:contract_past:{p['player_id']}",
            title=tr("Check data: contract date of {name} is before the export date", name=p["name"]), category="data_quality",
            severity="medium", evidence={"finding": p},
            diagnosis=tr("Contract expiry {date} is {days} days before the in-game date {as_of}. Check the import's in-game date and the contract column mapping.", date=p["contract_expiry"], days=p["days_past"], as_of=p["as_of"]),
        )
        actions.append({"priority_id": pr.id, "action": act, "key": pr.dedupe_key})
    req = documents.current(session, save_id, "squad_requirements")
    depth = SQ.positional_depth(session, save_id, req.body if req else None)
    for s in depth["shortages"]:
        pr, act = priorities.upsert_from_monitor(
            session, save_id, dedupe_key=f"depth:{s['group']}",
            title=tr("Squad depth below requirement in {group}", group=s["group"]), category="squad_depth",
            severity="medium", evidence={"shortage": s, "requirements_version": req.version},
            diagnosis=tr("{have} player(s) listed for {group}; your requirement is {required}.", have=s["have"], group=s["group"], required=s["required"]),
        )
        actions.append({"priority_id": pr.id, "action": act, "key": pr.dedupe_key})
    plan = check_plan(session, save_id, cfg)
    for f in plan.get("findings", []):
        key = f"plan:{f['type']}:{f.get('player_id') or f.get('objective_id')}"
        pr, act = priorities.upsert_from_monitor(
            session, save_id, dedupe_key=key, title=tr("Plan check: {detail}", detail=f["detail"]),
            category="strategy", severity="high" if f["type"] in ("contradiction", "contract_risk") else "medium",
            evidence={"finding": f, "plan_version": plan.get("plan_version")}, diagnosis=f["detail"],
        )
        actions.append({"priority_id": pr.id, "action": act, "key": pr.dedupe_key})
    return {
        "actions": actions,
        "created": sum(1 for a in actions if a["action"] == "created"),
        "refreshed": sum(1 for a in actions if a["action"] == "refreshed"),
        "unchanged": sum(1 for a in actions if a["action"] == "unchanged"),
    }


# Document kinds whose content the monitor reads.
MONITORED_DOCUMENT_KINDS = frozenset({"squad_requirements", "strategic_plan"})


def run_after_change(session: Session, save_id: str, cfg: AnalyticsDefaults, enabled: bool,
                     trigger: str) -> dict | None:
    """Automatic monitoring after an event that can change findings.

    Returns the run summary (with its trigger) or None when disabled. Uses the
    same de-duplication as a manual run, so repeated runs never duplicate.
    """
    if not enabled:
        return None
    session.flush()
    result = run(session, save_id, cfg)
    return {"trigger": trigger, "created": result["created"], "refreshed": result["refreshed"],
            "unchanged": result["unchanged"]}
