"""Contextual memory retrieval (brief §9.7).

Builds a bounded context for one question instead of loading the whole save.
Every item is labelled with its nature so the assistant cannot confuse
current state, history, human input and AI interpretation.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from save_assistant.core.i18n import tr
from save_assistant.intelligence import snapshots as S
from save_assistant.memory import decisions, documents, priorities, recommendations
from save_assistant.persistence.models import ImportBatch
from save_assistant.persistence.repo import require_save, scoped

TOPIC_CATEGORIES = {
    "recruitment": {"transfer_in", "loan_in"},
    "sales": {"transfer_out", "loan_out", "release"},
    "contracts": {"contract_renewal", "release"},
    "tactics": {"tactical_change", "squad_role"},
    "youth": {"youth_promotion", "loan_out"},
    "finance": {"financial", "contract_renewal"},
}


def club_context(session: Session, save_id: str) -> dict:
    save = require_save(session, save_id)
    squad = S.current_squad(session, save_id)
    batches = list(session.scalars(scoped(ImportBatch, save_id).order_by(ImportBatch.created_at.desc())))
    ident = documents.current(session, save_id, "sporting_identity")
    plan = documents.current(session, save_id, "strategic_plan")
    return {
        "nature": "current_state",
        "save": {"id": save.id, "name": save.name, "club": save.club_name},
        "latest_game_date": (lambda d: d.isoformat() if d else None)(S.latest_game_date(session, save_id)),
        "current_squad_size": len(squad),
        "own_competition": S.own_competition(session, save_id),
        "imports": {
            "total": len(batches),
            "imported": sum(1 for b in batches if b.status == "imported"),
            "latest": [
                {"id": b.id, "filename": b.filename, "scope": b.scope, "status": b.status,
                 "game_date": b.game_date.isoformat() if b.game_date else None}
                for b in batches[:5]
            ],
        },
        "sporting_identity": {"nature": "human_input", **(documents.to_dict(ident) or {"recorded": False})},
        "strategic_plan": {"nature": "human_input", **(documents.to_dict(plan) or {"recorded": False})},
        "previous_plan_versions": max(0, (plan.version - 1) if plan else 0),
        "open_priorities": [
            {"nature": "derived" if p.source == "monitor" else "human_input" if p.source == "user" else "ai_interpretation",
             "id": p.id, "title": p.title, "severity": p.severity, "category": p.category}
            for p in priorities.list_priorities(session, save_id)[:10]
        ],
    }


def retrieve(
    session: Session, save_id: str, *, topic: str | None = None,
    player_ids: list[str] | None = None, limit: int = 10,
) -> dict:
    require_save(session, save_id)
    cats = TOPIC_CATEGORIES.get(topic or "", None)
    decs = decisions.list_decisions(session, save_id, limit=500)
    def relevant(d):
        if player_ids and not set(player_ids) & set(d.related_player_ids or []):
            return False
        if cats and d.category not in cats:
            return False
        return True
    chosen = [d for d in decs if relevant(d)][:limit]
    recs = [r for r in recommendations.list_recs(session, save_id)
            if (not player_ids or set(player_ids) & set(r["related_player_ids"]))
            and (not topic or r["topic"] == topic or not cats)][:limit]
    return {
        "topic": topic,
        "player_ids": player_ids or [],
        "decisions": [
            {"nature": "historical_record", **_compact_decision(decisions.decision_to_dict(d))}
            for d in chosen
        ],
        "recommendations": [
            {"nature": "ai_interpretation" if r["author"] == "assistant" else "human_input",
             "made_on_game_date": r["game_date"],
             "warning": tr("Past assessment: re-check against current data before relying on it."),
             **{k: r[k] for k in ("id", "topic", "summary", "confidence", "status", "created_at")}}
            for r in recs
        ],
        "limits": {"max_items_per_kind": limit, "decisions_available": len(decs)},
    }


def _compact_decision(d: dict) -> dict:
    latest = {}
    for e in d["entries"]:
        if not e["superseded"]:
            latest[e["stage"]] = e["content"]
    return {
        "id": d["id"], "title": d["title"], "category": d["category"], "origin": d["origin"],
        "decided_on": d["decided_on"], "is_retroactive": d["is_retroactive"],
        "stages_completed": d["stages_completed"], "latest_by_stage": latest,
    }
