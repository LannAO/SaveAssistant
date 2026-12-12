"""Decision lifecycle (brief §9).

Diagnosis -> Projection -> Recommendation -> Human Decision -> Monitoring ->
Outcome Evaluation -> Learning. Each stage is an append-only entry; a
correction is a new entry with ``supersedes_id``.
"""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from save_assistant.core.errors import ValidationFailed
from save_assistant.core.i18n import tr
from save_assistant.persistence.models import Decision, DecisionEntry, Player, Recommendation
from save_assistant.persistence.repo import get_owned, require_save, scoped

STAGES = [
    "diagnosis", "projection", "recommendation", "human_decision",
    "monitoring", "outcome_evaluation", "learning",
]
ORIGINS = {"ai_accepted", "ai_modified", "ai_rejected", "independent"}
CATEGORIES = {
    "transfer_in", "transfer_out", "loan_in", "loan_out", "contract_renewal", "release",
    "youth_promotion", "tactical_change", "squad_role", "staff", "financial", "other",
}
Quality = Literal["good", "reasonable", "poor", "unclear"]


class Diagnosis(BaseModel):
    problem: str
    evidence: list[str] = Field(default_factory=list)


class Projection(BaseModel):
    scenarios: list[dict] = Field(default_factory=list)  # [{"option", "expected", "risks"}]
    note: str | None = None


class HumanDecision(BaseModel):
    decision: str
    justification: str | None = None  # optional by design (§9.3)
    alternatives_considered: list[str] = Field(default_factory=list)
    expected_outcome: str | None = None


class Monitoring(BaseModel):
    observation: str
    evidence: list[str] = Field(default_factory=list)


class OutcomeEvaluation(BaseModel):
    observed_outcome: str
    decision_quality: Quality
    decision_quality_rationale: str
    execution_quality: Quality = "unclear"
    outcome_quality: Quality
    external_circumstances: list[str] = Field(default_factory=list)
    evidence: list[str] = Field(default_factory=list)


class Learning(BaseModel):
    lesson: str
    applies_to: list[str] = Field(default_factory=list)


class RecommendationRef(BaseModel):
    recommendation_id: str


STAGE_MODELS = {
    "diagnosis": Diagnosis,
    "projection": Projection,
    "recommendation": RecommendationRef,
    "human_decision": HumanDecision,
    "monitoring": Monitoring,
    "outcome_evaluation": OutcomeEvaluation,
    "learning": Learning,
}


def _validate_stage(stage: str, content: dict) -> dict:
    if stage not in STAGE_MODELS:
        raise ValidationFailed(tr("stage must be one of {options}", options=STAGES))
    try:
        return STAGE_MODELS[stage].model_validate(content).model_dump(mode="json")
    except Exception as exc:
        raise ValidationFailed(tr("Invalid {stage} content: {error}", stage=stage, error=exc)) from exc


def create_decision(
    session: Session,
    save_id: str,
    *,
    title: str,
    category: str,
    origin: str,
    human_decision: dict,
    recommendation_id: str | None = None,
    decided_on: date | None = None,
    period_label: str | None = None,
    is_retroactive: bool = False,
    related_player_ids: list[str] | None = None,
    related_objective_ids: list[str] | None = None,
    diagnosis: dict | None = None,
    author: str = "user",
) -> Decision:
    require_save(session, save_id)
    if origin not in ORIGINS:
        raise ValidationFailed(tr("origin must be one of {options}", options=sorted(ORIGINS)))
    if category not in CATEGORIES:
        raise ValidationFailed(tr("category must be one of {options}", options=sorted(CATEGORIES)))
    if origin == "independent" and recommendation_id:
        raise ValidationFailed(tr("An independent decision cannot reference a recommendation"))
    if origin != "independent" and not recommendation_id:
        raise ValidationFailed(tr("origin '{origin}' requires recommendation_id", origin=origin))
    if recommendation_id:
        get_owned(session, Recommendation, save_id, recommendation_id)
    for pid in related_player_ids or []:
        get_owned(session, Player, save_id, pid)
    decision = Decision(
        save_id=save_id, title=title, category=category, origin=origin,
        is_retroactive=is_retroactive, recommendation_id=recommendation_id,
        decided_on=decided_on, period_label=period_label,
        related_player_ids=related_player_ids or [],
        related_objective_ids=related_objective_ids or [],
    )
    session.add(decision)
    session.flush()
    if diagnosis:
        add_entry(session, save_id, decision.id, "diagnosis", diagnosis, author=author)
    if recommendation_id:
        add_entry(session, save_id, decision.id, "recommendation",
                  {"recommendation_id": recommendation_id}, author="system")
        from save_assistant.memory.recommendations import set_status

        status = {"ai_accepted": "accepted", "ai_modified": "modified", "ai_rejected": "rejected"}[origin]
        set_status(session, save_id, recommendation_id, status, note=f"Decision {decision.id}")
    add_entry(session, save_id, decision.id, "human_decision", human_decision, author=author,
              game_date=decided_on)
    return decision


def add_entry(
    session: Session, save_id: str, decision_id: str, stage: str, content: dict, *,
    author: str = "user", supersedes_id: str | None = None,
    methodology_version: str | None = None, game_date: date | None = None,
) -> DecisionEntry:
    decision = get_owned(session, Decision, save_id, decision_id)
    clean = _validate_stage(stage, content)
    if supersedes_id:
        old = get_owned(session, DecisionEntry, save_id, supersedes_id)
        if old.decision_id != decision.id or old.stage != stage:
            raise ValidationFailed(tr("A correction must supersede an entry of the same decision and stage"))
    entry = DecisionEntry(
        save_id=save_id, decision_id=decision.id, stage=stage, content=clean, author=author,
        supersedes_id=supersedes_id, methodology_version=methodology_version, game_date=game_date,
    )
    session.add(entry)
    session.flush()
    return entry


def decision_to_dict(d: Decision) -> dict:
    superseded = {e.supersedes_id for e in d.entries if e.supersedes_id}
    entries = [
        {
            "id": e.id, "stage": e.stage, "content": e.content, "author": e.author,
            "supersedes_id": e.supersedes_id, "superseded": e.id in superseded,
            "methodology_version": e.methodology_version,
            "game_date": e.game_date.isoformat() if e.game_date else None,
            "created_at": e.created_at.isoformat(),
        }
        for e in d.entries
    ]
    current = {}
    for e in entries:
        if not e["superseded"]:
            current.setdefault(e["stage"], []).append(e)
    return {
        "id": d.id, "title": d.title, "category": d.category, "origin": d.origin,
        "is_retroactive": d.is_retroactive, "recommendation_id": d.recommendation_id,
        "decided_on": d.decided_on.isoformat() if d.decided_on else None,
        "period_label": d.period_label, "related_player_ids": d.related_player_ids,
        "related_objective_ids": d.related_objective_ids,
        "stages_completed": [s for s in STAGES if s in current],
        "entries": entries, "created_at": d.created_at.isoformat(),
    }


def list_decisions(
    session: Session, save_id: str, *, player_id: str | None = None,
    category: str | None = None, limit: int = 100,
) -> list[Decision]:
    q = scoped(Decision, save_id).order_by(Decision.created_at.desc())
    if category:
        q = q.where(Decision.category == category)
    rows = list(session.scalars(q))
    if player_id:
        rows = [d for d in rows if player_id in (d.related_player_ids or [])]
    return rows[:limit]
