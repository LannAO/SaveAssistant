"""Tools the Sporting Director may call.

Every tool is bound to the conversation's save through ``ToolContext``; no
tool accepts a save_id from the model. Tools only read intelligence or write
memory records (recommendations, decisions the user reports). None can act
on the game — the application has no channel to Football Manager at all.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from save_assistant.analytics import confidence as C
from save_assistant.assistant.providers.base import ToolSpec
from save_assistant.core.config import AnalyticsDefaults
from save_assistant.intelligence import competition, players, recruitment, squad, tactics
from save_assistant.memory import (
    consistency,
    decisions,
    documents,
    priorities,
    recommendations,
    retrieval,
)


@dataclass
class ToolContext:
    session: Session
    save_id: str
    cfg: AnalyticsDefaults
    conversation_id: str | None = None


@dataclass
class Tool:
    name: str
    description: str
    args: type[BaseModel]
    handler: Callable[[ToolContext, BaseModel], dict]

    def spec(self) -> ToolSpec:
        schema = self.args.model_json_schema()
        schema.pop("title", None)
        return ToolSpec(self.name, self.description, schema)


class NoArgs(BaseModel):
    pass


class GroupArgs(BaseModel):
    group: str = Field(description="Position group: GK, CB, FB, WB, DM, CM, WM, AM, W, ST")
    pool_scope: Literal["own_squad", "scouting", "all"] = "all"
    metrics: list[str] | None = Field(None, description="stat.* fields; omit for all comparable ones")


class PlayerArgs(BaseModel):
    player_id: str


class SearchArgs(BaseModel):
    query: str | None = Field(None, description="Part of a player name; omit to list everyone")


class CompareArgs(BaseModel):
    player_ids: list[str] = Field(min_length=2)
    fields: list[str] | None = None


class RecruitArgs(BaseModel):
    group: str
    max_age: int | None = None
    max_wage: float | None = None
    max_value: float | None = None
    competition: str | None = None
    metrics: list[str] | None = None
    sort_by: str | None = None
    limit: int = 15


class TacticNameArgs(BaseModel):
    name: str = "default"


class WhatIfArgs(BaseModel):
    name: str = "default"
    changes: list[dict] = Field(
        description="[{slot_id, player_id?, role?, duty?, position?, side?}]"
    )


class MemoryArgs(BaseModel):
    topic: str | None = Field(None, description="recruitment, sales, contracts, tactics, youth, finance")
    player_ids: list[str] | None = None
    limit: int = 10


class ConfidenceArgs(BaseModel):
    factors: dict[str, dict] = Field(
        description="name -> {level: high|moderate|low|unknown, reason}. Build factors from tool outputs."
    )


class RecommendArgs(BaseModel):
    topic: str
    summary: str
    problem: str
    rationale: str
    alternatives: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    expected_benefits: list[str] = Field(default_factory=list)
    confidence: Literal["high", "moderate", "low"]
    confidence_reasons: list[str] = Field(min_length=1)
    evidence: list[str] = Field(
        min_length=1, description="References to tool outputs: snapshot ids, metric names, values"
    )
    related_player_ids: list[str] = Field(default_factory=list)


class UserDecisionArgs(BaseModel):
    title: str
    category: str
    decision: str = Field(description="What the user says they decided")
    justification: str | None = Field(None, description="Only if the user gave one")
    origin: Literal["ai_accepted", "ai_modified", "ai_rejected", "independent"]
    recommendation_id: str | None = None
    related_player_ids: list[str] = Field(default_factory=list)
    is_retroactive: bool = False


class PriorityArgs(BaseModel):
    title: str
    category: str
    severity: Literal["high", "medium", "low"]
    diagnosis: str
    evidence: dict


def _requirements(ctx):
    doc = documents.current(ctx.session, ctx.save_id, "squad_requirements")
    return doc.body if doc else None


def _tactic(ctx, name):
    return documents.require_current(ctx.session, ctx.save_id, "tactical_setup", name).body


TOOLS: list[Tool] = [
    Tool("get_club_context", "Save, club, latest in-game date, imports, current sporting identity, "
         "current strategic plan and open priorities.", NoArgs,
         lambda c, a: retrieval.club_context(c.session, c.save_id)),
    Tool("get_squad_overview", "Current squad from the latest own-squad import: positions, age, "
         "contract, wage, minutes and sample reliability.", NoArgs,
         lambda c, a: squad.squad_overview(c.session, c.save_id, c.cfg)),
    Tool("get_positional_depth", "Players per position group and shortages versus the user's "
         "configured squad requirements.", NoArgs,
         lambda c, a: squad.positional_depth(c.session, c.save_id, _requirements(c))),
    Tool("get_contract_watch", "Squad contracts ending within the configured window.", NoArgs,
         lambda c, a: squad.contract_watch(c.session, c.save_id, c.cfg.contract_watch_days)),
    Tool("get_wage_structure", "Wage distribution and concentration of the current squad.", NoArgs,
         lambda c, a: squad.wage_structure(c.session, c.save_id)),
    Tool("get_performance_table", "Per-90/rate metrics and percentiles for one position group.",
         GroupArgs, lambda c, a: squad.performance_table(
             c.session, c.save_id, c.cfg, group=a.group, pool_scope=a.pool_scope, metrics=a.metrics)),
    Tool("search_players", "Find players (squad and scouted) by name to get their player_id.",
         SearchArgs, lambda c, a: {"players": players.list_players(c.session, c.save_id, a.query)}),
    Tool("get_player_profile", "One player's latest data, per-90 output, history and observed "
         "attribute development.", PlayerArgs,
         lambda c, a: players.player_profile(c.session, c.save_id, a.player_id, c.cfg)),
    Tool("compare_players", "Side-by-side comparison of players' latest data.", CompareArgs,
         lambda c, a: players.compare_players(c.session, c.save_id, a.player_ids, c.cfg, a.fields)),
    Tool("get_competitive_context", "Where a player's numbers were produced, percentile within "
         "that competition, and transferability if the user configured levels.", PlayerArgs,
         lambda c, a: competition.competition_context(c.session, c.save_id, a.player_id, c.cfg)),
    Tool("search_recruitment_candidates", "Scouted players for a position group, filtered by "
         "explicit criteria and compared with current squad players.", RecruitArgs,
         lambda c, a: recruitment.candidates(c.session, c.save_id, c.cfg, **a.model_dump())),
    Tool("analyze_tactical_setup", "Structural checks of the user's recorded tactical setup.",
         TacticNameArgs, lambda c, a: tactics.analyze(c.session, c.save_id, _tactic(c, a.name))),
    Tool("tactical_what_if", "Re-run tactical checks with hypothetical slot changes.", WhatIfArgs,
         lambda c, a: tactics.what_if(c.session, c.save_id, _tactic(c, a.name), a.changes)),
    Tool("check_plan_consistency", "Contradictions between strategic plan and squad reality.",
         NoArgs, lambda c, a: consistency.check_plan(c.session, c.save_id, c.cfg)),
    Tool("retrieve_memory", "Past decisions and recommendations relevant to a topic or players.",
         MemoryArgs, lambda c, a: retrieval.retrieve(
             c.session, c.save_id, topic=a.topic, player_ids=a.player_ids, limit=a.limit)),
    Tool("assess_confidence", "Rule-based confidence in evidence (weakest factor).",
         ConfidenceArgs, lambda c, a: C.assess(a.factors)),
    Tool("register_recommendation", "Record a recommendation you are making, with evidence.",
         RecommendArgs, lambda c, a: recommendations.to_dict(c.session, recommendations.create(
             c.session, c.save_id, conversation_id=c.conversation_id, author="assistant",
             **a.model_dump()))),
    Tool("record_user_decision", "Record a decision the user has told you they made. Never use "
         "for decisions the user has not stated.", UserDecisionArgs,
         lambda c, a: decisions.decision_to_dict(decisions.create_decision(
             c.session, c.save_id, title=a.title, category=a.category, origin=a.origin,
             recommendation_id=a.recommendation_id, related_player_ids=a.related_player_ids,
             is_retroactive=a.is_retroactive,
             human_decision={"decision": a.decision, "justification": a.justification},
             author="assistant_on_user_statement"))),
    Tool("suggest_priority", "Add an evidence-backed item to the club's priority board.",
         PriorityArgs, lambda c, a: priorities.to_dict(c.session, priorities.create(
             c.session, c.save_id, source="assistant", **a.model_dump()))),
]

BY_NAME = {t.name: t for t in TOOLS}
