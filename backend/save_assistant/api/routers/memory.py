from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from save_assistant.api.deps import get_session, get_settings
from save_assistant.core.config import Settings
from save_assistant.memory import decisions, monitor, priorities, recommendations, retrieval
from save_assistant.persistence.models import Decision, Priority, Recommendation
from save_assistant.persistence.repo import get_owned, require_save

router = APIRouter(tags=["memory"])


class DecisionIn(BaseModel):
    title: str
    category: str
    origin: str
    human_decision: dict
    recommendation_id: str | None = None
    decided_on: date | None = None
    period_label: str | None = None
    is_retroactive: bool = False
    related_player_ids: list[str] = []
    related_objective_ids: list[str] = []
    diagnosis: dict | None = None


@router.post("/saves/{save_id}/decisions", status_code=201)
def create_decision(save_id: str, body: DecisionIn, session: Session = Depends(get_session)):
    d = decisions.create_decision(session, save_id, **body.model_dump())
    session.refresh(d)
    return decisions.decision_to_dict(d)


@router.get("/saves/{save_id}/decisions")
def list_decisions(save_id: str, player_id: str | None = None, category: str | None = None,
                   session: Session = Depends(get_session)):
    require_save(session, save_id)
    return [decisions.decision_to_dict(d) for d in
            decisions.list_decisions(session, save_id, player_id=player_id, category=category)]


@router.get("/saves/{save_id}/decisions/{decision_id}")
def get_decision(save_id: str, decision_id: str, session: Session = Depends(get_session)):
    return decisions.decision_to_dict(get_owned(session, Decision, save_id, decision_id))


class EntryIn(BaseModel):
    stage: str
    content: dict
    supersedes_id: str | None = None
    game_date: date | None = None


@router.post("/saves/{save_id}/decisions/{decision_id}/entries", status_code=201)
def add_entry(save_id: str, decision_id: str, body: EntryIn, session: Session = Depends(get_session)):
    decisions.add_entry(session, save_id, decision_id, body.stage, body.content,
                        supersedes_id=body.supersedes_id, game_date=body.game_date)
    d = get_owned(session, Decision, save_id, decision_id)
    session.refresh(d)
    return decisions.decision_to_dict(d)


class RecIn(BaseModel):
    topic: str
    summary: str
    rationale: str
    confidence: str
    confidence_reasons: list[str]
    evidence: list
    problem: str | None = None
    alternatives: list = []
    risks: list = []
    expected_benefits: list = []
    related_player_ids: list[str] = []
    game_date: date | None = None


@router.post("/saves/{save_id}/recommendations", status_code=201)
def create_rec(save_id: str, body: RecIn, session: Session = Depends(get_session)):
    r = recommendations.create(session, save_id, author="user", **body.model_dump())
    return recommendations.to_dict(session, r)


@router.get("/saves/{save_id}/recommendations")
def list_recs(save_id: str, status: str | None = None, session: Session = Depends(get_session)):
    require_save(session, save_id)
    return recommendations.list_recs(session, save_id, status)


class RecStatusIn(BaseModel):
    status: str
    note: str | None = None


@router.post("/saves/{save_id}/recommendations/{rec_id}/status")
def rec_status(save_id: str, rec_id: str, body: RecStatusIn, session: Session = Depends(get_session)):
    recommendations.set_status(session, save_id, rec_id, body.status, body.note)
    return recommendations.to_dict(session, get_owned(session, Recommendation, save_id, rec_id))


class PriorityIn(BaseModel):
    title: str
    category: str
    severity: str
    evidence: dict = {}
    diagnosis: str | None = None


@router.post("/saves/{save_id}/priorities", status_code=201)
def create_priority(save_id: str, body: PriorityIn, session: Session = Depends(get_session)):
    p = priorities.create(session, save_id, source="user", **body.model_dump())
    return priorities.to_dict(session, p)


@router.get("/saves/{save_id}/priorities")
def list_priorities(save_id: str, include_closed: bool = False, session: Session = Depends(get_session)):
    require_save(session, save_id)
    return [priorities.to_dict(session, p) for p in priorities.list_priorities(session, save_id, include_closed)]


class PriorityPatch(BaseModel):
    severity: str | None = None
    status: str | None = None
    title: str | None = None
    diagnosis: str | None = None
    decision_id: str | None = None


@router.patch("/saves/{save_id}/priorities/{priority_id}")
def patch_priority(save_id: str, priority_id: str, body: PriorityPatch, session: Session = Depends(get_session)):
    priorities.update(session, save_id, priority_id, author="user", **body.model_dump())
    return priorities.to_dict(session, get_owned(session, Priority, save_id, priority_id))


@router.post("/saves/{save_id}/monitor/run")
def run_monitor(save_id: str, session: Session = Depends(get_session), settings: Settings = Depends(get_settings)):
    require_save(session, save_id)
    return monitor.run(session, save_id, settings.analytics)


@router.get("/saves/{save_id}/memory/context")
def memory_context(save_id: str, session: Session = Depends(get_session)):
    return retrieval.club_context(session, save_id)


@router.get("/saves/{save_id}/memory/retrieve")
def memory_retrieve(save_id: str, topic: str | None = None, player_id: list[str] | None = None,
                    limit: int = 10, session: Session = Depends(get_session)):
    return retrieval.retrieve(session, save_id, topic=topic, player_ids=player_id, limit=limit)
