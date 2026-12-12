"""Validated bodies of versioned documents. Content comes from the user."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, model_validator


class SportingIdentityBody(BaseModel):
    """Desired identity. Free-form text where the user's own words matter."""

    style_of_play: str | None = None
    tactical_principles: list[str] = Field(default_factory=list)
    preferred_formations: list[str] = Field(default_factory=list)
    playing_intensity: str | None = None
    possession_preference: str | None = None
    defensive_approach: str | None = None
    recruitment_philosophy: str | None = None
    player_profile_preferences: list[str] = Field(default_factory=list)
    development_philosophy: str | None = None
    youth_priorities: list[str] = Field(default_factory=list)
    financial_principles: list[str] = Field(default_factory=list)
    sporting_ambition: str | None = None
    current_reality_notes: str | None = Field(
        None, description="The user's description of the club as it is today"
    )


class Horizon(BaseModel):
    key: str
    label: str
    description: str | None = Field(None, description="User-defined boundary, e.g. 'until January'")


DEFAULT_HORIZON_KEYS = ["immediate", "very_short", "short", "medium", "long"]


class Objective(BaseModel):
    id: str
    horizon: str
    description: str
    category: str = "sporting"
    status: Literal["active", "achieved", "abandoned", "missed"] = "active"
    related_player_ids: list[str] = Field(default_factory=list)


class StrategicPlanBody(BaseModel):
    horizons: list[Horizon] = Field(
        default_factory=lambda: [Horizon(key=k, label=k.replace("_", " ")) for k in DEFAULT_HORIZON_KEYS]
    )
    objectives: list[Objective] = Field(default_factory=list)
    indispensable_player_ids: list[str] = Field(default_factory=list)
    available_for_sale_player_ids: list[str] = Field(default_factory=list)
    recruitment_priorities: list[str] = Field(default_factory=list)
    financial_constraints: list[str] = Field(default_factory=list)
    youth_development: list[str] = Field(default_factory=list)
    notes: str | None = None

    @model_validator(mode="after")
    def _check(self) -> StrategicPlanBody:
        keys = [h.key for h in self.horizons]
        if len(set(keys)) != len(keys):
            raise ValueError("Horizon keys must be unique")
        ids = [o.id for o in self.objectives]
        if len(set(ids)) != len(ids):
            raise ValueError("Objective ids must be unique")
        for o in self.objectives:
            if o.horizon not in keys:
                raise ValueError(f"Objective {o.id} uses unknown horizon '{o.horizon}'")
        return self


class SquadRequirementsBody(BaseModel):
    """User-set minimum players per position group (no built-in defaults)."""

    min_players_per_group: dict[str, int] = Field(default_factory=dict)
    notes: str | None = None


class TacticalSlot(BaseModel):
    slot_id: str
    position: str  # FM base code, e.g. D, DM, AM, ST
    side: str = ""  # R, L, C or ""
    role: str | None = None
    duty: str | None = None
    player_id: str | None = None
    instructions: list[str] = Field(default_factory=list)


class TacticalSetupBody(BaseModel):
    formation: str
    slots: list[TacticalSlot]
    team_instructions: list[str] = Field(default_factory=list)
    notes: str | None = None

    @model_validator(mode="after")
    def _check(self) -> TacticalSetupBody:
        ids = [s.slot_id for s in self.slots]
        if len(set(ids)) != len(ids):
            raise ValueError("slot_id values must be unique")
        return self


KINDS: dict[str, type[BaseModel]] = {
    "sporting_identity": SportingIdentityBody,
    "strategic_plan": StrategicPlanBody,
    "squad_requirements": SquadRequirementsBody,
    "tactical_setup": TacticalSetupBody,
}
