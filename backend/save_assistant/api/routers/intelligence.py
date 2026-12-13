from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from save_assistant.analytics import confidence as C
from save_assistant.analytics.methodology import ALL
from save_assistant.api.deps import get_session, get_settings
from save_assistant.core.config import Settings
from save_assistant.intelligence import competition, players, recruitment, scouting, squad, tactics
from save_assistant.memory import consistency, documents
from save_assistant.persistence.repo import require_save

router = APIRouter(tags=["intelligence"])


def _cfg(settings: Settings):
    return settings.analytics


@router.get("/methodology")
def methodology(settings: Settings = Depends(get_settings)):
    return {"versions": ALL, "configurable_defaults": settings.analytics.__dict__}


@router.get("/saves/{save_id}/squad")
def squad_overview(save_id: str, session: Session = Depends(get_session), settings: Settings = Depends(get_settings)):
    require_save(session, save_id)
    return squad.squad_overview(session, save_id, _cfg(settings))


@router.get("/saves/{save_id}/scouting")
def scouting_list(save_id: str, session: Session = Depends(get_session)):
    require_save(session, save_id)
    return scouting.scouting_list(session, save_id)


class MarkIn(BaseModel):
    status: str
    note: str | None = None


@router.post("/saves/{save_id}/scouting/{player_id}/mark")
def scouting_mark(save_id: str, player_id: str, body: MarkIn, session: Session = Depends(get_session)):
    require_save(session, save_id)
    return scouting.set_mark(session, save_id, player_id, body.status, body.note)


@router.get("/saves/{save_id}/scouting/{player_id}/marks")
def scouting_mark_history(save_id: str, player_id: str, session: Session = Depends(get_session)):
    require_save(session, save_id)
    return scouting.mark_history(session, save_id, player_id)


@router.get("/saves/{save_id}/field-labels")
def field_labels(save_id: str, session: Session = Depends(get_session)):
    """Field -> the column name in the user's own export (from the mappings
    that produced this save's data), so the interface can show FM's words."""
    require_save(session, save_id)
    return squad.field_labels(session, save_id)


@router.get("/saves/{save_id}/squad/depth")
def depth(save_id: str, session: Session = Depends(get_session)):
    require_save(session, save_id)
    req = documents.current(session, save_id, "squad_requirements")
    return squad.positional_depth(session, save_id, req.body if req else None)


@router.get("/saves/{save_id}/squad/contracts")
def contracts(save_id: str, window_days: int | None = None, session: Session = Depends(get_session),
              settings: Settings = Depends(get_settings)):
    require_save(session, save_id)
    return squad.contract_watch(session, save_id, window_days or settings.analytics.contract_watch_days)


@router.get("/saves/{save_id}/squad/wages")
def wages(save_id: str, session: Session = Depends(get_session)):
    require_save(session, save_id)
    return squad.wage_structure(session, save_id)


@router.get("/saves/{save_id}/performance")
def performance(save_id: str, group: str, pool_scope: str = "all", metrics: list[str] | None = Query(None),
                session: Session = Depends(get_session), settings: Settings = Depends(get_settings)):
    require_save(session, save_id)
    return squad.performance_table(session, save_id, _cfg(settings), group=group,
                                   pool_scope=pool_scope, metrics=metrics)


@router.get("/saves/{save_id}/players")
def list_players(save_id: str, q: str | None = None, session: Session = Depends(get_session)):
    require_save(session, save_id)
    return players.list_players(session, save_id, q)


@router.get("/saves/{save_id}/players/{player_id}")
def player(save_id: str, player_id: str, session: Session = Depends(get_session),
           settings: Settings = Depends(get_settings)):
    return players.player_profile(session, save_id, player_id, _cfg(settings))


@router.get("/saves/{save_id}/players/{player_id}/competition-context")
def comp_context(save_id: str, player_id: str, session: Session = Depends(get_session),
                 settings: Settings = Depends(get_settings)):
    return competition.competition_context(session, save_id, player_id, _cfg(settings))


class CompareIn(BaseModel):
    player_ids: list[str]
    fields: list[str] | None = None


@router.post("/saves/{save_id}/players/compare")
def compare(save_id: str, body: CompareIn, session: Session = Depends(get_session),
            settings: Settings = Depends(get_settings)):
    return players.compare_players(session, save_id, body.player_ids, _cfg(settings), body.fields)


@router.get("/saves/{save_id}/recruitment")
def recruit(save_id: str, group: str, max_age: int | None = None, max_wage: float | None = None,
            max_value: float | None = None, competition: str | None = None,
            metrics: list[str] | None = Query(None), sort_by: str | None = None, limit: int = 25,
            session: Session = Depends(get_session), settings: Settings = Depends(get_settings)):
    require_save(session, save_id)
    return recruitment.candidates(session, save_id, _cfg(settings), group=group, max_age=max_age,
                                  max_wage=max_wage, max_value=max_value, competition=competition,
                                  metrics=metrics, sort_by=sort_by, limit=limit)


@router.get("/saves/{save_id}/tactics/{name}/analysis")
def tactic_analysis(save_id: str, name: str, session: Session = Depends(get_session)):
    doc = documents.require_current(session, save_id, "tactical_setup", name)
    return {"version": doc.version, **tactics.analyze(session, save_id, doc.body)}


class WhatIfIn(BaseModel):
    changes: list[dict]


@router.post("/saves/{save_id}/tactics/{name}/what-if")
def tactic_what_if(save_id: str, name: str, body: WhatIfIn, session: Session = Depends(get_session)):
    doc = documents.require_current(session, save_id, "tactical_setup", name)
    return tactics.what_if(session, save_id, doc.body, body.changes)


@router.get("/saves/{save_id}/plan/consistency")
def plan_consistency(save_id: str, session: Session = Depends(get_session),
                     settings: Settings = Depends(get_settings)):
    require_save(session, save_id)
    return consistency.check_plan(session, save_id, _cfg(settings))


class ConfidenceIn(BaseModel):
    factors: dict[str, dict]


@router.post("/confidence")
def assess_confidence(body: ConfidenceIn):
    return C.assess(body.factors)
