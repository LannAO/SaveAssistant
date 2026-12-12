"""Deterministic consistency checks between plan, identity and squad reality."""

from __future__ import annotations

from sqlalchemy.orm import Session

from save_assistant.analytics.metrics import days_between
from save_assistant.core.config import AnalyticsDefaults
from save_assistant.core.i18n import tr
from save_assistant.intelligence import snapshots as S
from save_assistant.memory import documents


def check_plan(session: Session, save_id: str, cfg: AnalyticsDefaults) -> dict:
    plan_doc = documents.current(session, save_id, "strategic_plan")
    if plan_doc is None:
        return {"available": False, "reason": tr("No strategic plan recorded.")}
    plan = plan_doc.body
    squad = S.current_squad(session, save_id)
    names = S.player_names(session, save_id, set(plan["indispensable_player_ids"]) | set(plan["available_for_sale_player_ids"]))
    findings = []
    both = set(plan["indispensable_player_ids"]) & set(plan["available_for_sale_player_ids"])
    for pid in both:
        findings.append({"type": "contradiction", "player_id": pid, "name": names.get(pid),
                         "detail": tr("Player is marked both indispensable and available for sale.")})
    for pid in plan["indispensable_player_ids"]:
        snap = squad.get(pid)
        if snap is None:
            findings.append({"type": "not_in_squad", "player_id": pid, "name": names.get(pid),
                             "detail": tr("Indispensable player is not in the latest own-squad import.")})
            continue
        days = days_between(snap.game_date.isoformat(), snap.data.get("contract_expiry"))
        if days is not None and days <= cfg.contract_watch_days:
            findings.append({"type": "contract_risk", "player_id": pid, "name": names.get(pid),
                             "detail": tr("Indispensable player's contract ends in {days} in-game days.", days=days),
                             "contract_expiry": snap.data.get("contract_expiry")})
    for o in plan["objectives"]:
        for pid in o.get("related_player_ids", []):
            if pid not in squad:
                findings.append({"type": "objective_player_absent", "objective_id": o["id"], "player_id": pid,
                                 "detail": tr("Objective references a player not in the current squad.")})
    return {"available": True, "plan_version": plan_doc.version, "findings": findings}
