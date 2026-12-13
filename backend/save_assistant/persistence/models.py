"""ORM entities.

Rules enforced here and in repositories:
- Every save-owned row has a non-null ``save_id`` (isolation boundary).
- Observations (snapshots), plan/identity versions, decision entries,
  recommendation events and priority events are append-only.
- Raw source rows are kept verbatim next to the canonical values.
"""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from save_assistant.core.clock import utcnow
from save_assistant.core.db import Base
from save_assistant.core.ids import new_id


def _id() -> Mapped[str]:
    return mapped_column(String(32), primary_key=True, default=new_id)


def _save_fk() -> Mapped[str]:
    return mapped_column(
        String(32), ForeignKey("saves.id", ondelete="CASCADE"), nullable=False, index=True
    )


def _created() -> Mapped[datetime]:
    return mapped_column(DateTime, default=utcnow, nullable=False)


# --------------------------------------------------------------------------- saves


class Save(Base):
    __tablename__ = "saves"

    id: Mapped[str] = _id()
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    club_name: Mapped[str | None] = mapped_column(String(200))
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = _created()


# ----------------------------------------------------------------------- ingestion


class SchemaMapping(Base):
    """How one real export format maps to canonical fields.

    Mappings are format-level (not save data) and versioned: a change creates
    a new version so old imports stay explained by the mapping they used.
    """

    __tablename__ = "schema_mappings"
    __table_args__ = (UniqueConstraint("name", "version"),)

    id: Mapped[str] = _id()
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    definition: Mapped[dict] = mapped_column(nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = _created()


class ImportBatch(Base):
    __tablename__ = "import_batches"
    __table_args__ = (UniqueConstraint("save_id", "sha256"),)

    id: Mapped[str] = _id()
    save_id: Mapped[str] = _save_fk()
    filename: Mapped[str] = mapped_column(String(500), nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    content: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    container_type: Mapped[str] = mapped_column(String(20), nullable=False)
    encoding: Mapped[str | None] = mapped_column(String(40))
    delimiter: Mapped[str | None] = mapped_column(String(4))
    header: Mapped[list | None] = mapped_column()
    row_count: Mapped[int | None] = mapped_column(Integer)
    profile: Mapped[dict | None] = mapped_column()
    # own_squad | scouting | other — declared by the user at upload
    scope: Mapped[str] = mapped_column(String(20), nullable=False, default="other")
    label: Mapped[str | None] = mapped_column(String(200))
    game_date: Mapped[date | None] = mapped_column(Date)
    # received -> profiled -> imported | failed
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="received")
    mapping_id: Mapped[str | None] = mapped_column(ForeignKey("schema_mappings.id"))
    report: Mapped[dict | None] = mapped_column()
    created_at: Mapped[datetime] = _created()
    imported_at: Mapped[datetime | None] = mapped_column(DateTime)


class ImportIssue(Base):
    __tablename__ = "import_issues"

    id: Mapped[str] = _id()
    save_id: Mapped[str] = _save_fk()
    batch_id: Mapped[str] = mapped_column(
        ForeignKey("import_batches.id", ondelete="CASCADE"), nullable=False, index=True
    )
    row_number: Mapped[int | None] = mapped_column(Integer)
    column: Mapped[str | None] = mapped_column(String(200))
    severity: Mapped[str] = mapped_column(String(10), nullable=False)  # error | warning
    code: Mapped[str] = mapped_column(String(60), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    raw_value: Mapped[str | None] = mapped_column(Text)


# ------------------------------------------------------------------------ players


class Player(Base):
    __tablename__ = "players"

    id: Mapped[str] = _id()
    save_id: Mapped[str] = _save_fk()
    display_name: Mapped[str] = mapped_column(String(300), nullable=False)
    created_at: Mapped[datetime] = _created()

    snapshots: Mapped[list[PlayerSnapshot]] = relationship(back_populates="player")


class PlayerAlias(Base):
    """Evidence that links source rows to a player (source uid or composite key)."""

    __tablename__ = "player_aliases"
    __table_args__ = (UniqueConstraint("save_id", "kind", "key"),)

    id: Mapped[str] = _id()
    save_id: Mapped[str] = _save_fk()
    player_id: Mapped[str] = mapped_column(
        ForeignKey("players.id", ondelete="CASCADE"), nullable=False, index=True
    )
    kind: Mapped[str] = mapped_column(String(20), nullable=False)
    key: Mapped[str] = mapped_column(String(500), nullable=False)
    normalized_name: Mapped[str | None] = mapped_column(String(300), index=True)
    first_batch_id: Mapped[str | None] = mapped_column(ForeignKey("import_batches.id"))
    created_at: Mapped[datetime] = _created()


class IdentityReview(Base):
    """An ambiguous row waiting for a human to say who it is. Nothing is merged."""

    __tablename__ = "identity_reviews"

    id: Mapped[str] = _id()
    save_id: Mapped[str] = _save_fk()
    batch_id: Mapped[str] = mapped_column(
        ForeignKey("import_batches.id", ondelete="CASCADE"), nullable=False
    )
    row_number: Mapped[int] = mapped_column(Integer, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    observed: Mapped[dict] = mapped_column(nullable=False)  # canonical values + raw row
    alias_kind: Mapped[str] = mapped_column(String(20), nullable=False)
    alias_key: Mapped[str] = mapped_column(String(500), nullable=False)
    candidate_player_ids: Mapped[list] = mapped_column(nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="open")
    resolution: Mapped[str | None] = mapped_column(String(20))  # linked | new_player
    resolved_player_id: Mapped[str | None] = mapped_column(ForeignKey("players.id"))
    created_at: Mapped[datetime] = _created()
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime)


class PlayerSnapshot(Base):
    """What one import said about one player at one in-game date. Append-only."""

    __tablename__ = "player_snapshots"
    __table_args__ = (
        UniqueConstraint("batch_id", "player_id"),
        Index("ix_snapshot_save_player_date", "save_id", "player_id", "game_date"),
    )

    id: Mapped[str] = _id()
    save_id: Mapped[str] = _save_fk()
    player_id: Mapped[str] = mapped_column(
        ForeignKey("players.id", ondelete="CASCADE"), nullable=False
    )
    batch_id: Mapped[str] = mapped_column(
        ForeignKey("import_batches.id", ondelete="CASCADE"), nullable=False
    )
    scope: Mapped[str] = mapped_column(String(20), nullable=False)
    game_date: Mapped[date] = mapped_column(Date, nullable=False)
    row_number: Mapped[int] = mapped_column(Integer, nullable=False)
    data: Mapped[dict] = mapped_column(nullable=False)  # canonical field -> value
    raw: Mapped[dict] = mapped_column(nullable=False)  # original header -> cell text
    created_at: Mapped[datetime] = _created()

    player: Mapped[Player] = relationship(back_populates="snapshots")


# ------------------------------------------------------------- club configuration


class CompetitionLevel(Base):
    """User-supplied ordinal level of a competition (1 = highest). Optional.

    Save Assistant ships no league coefficients; without these rows,
    transferability is reported as "not assessed".
    """

    __tablename__ = "competition_levels"
    __table_args__ = (UniqueConstraint("save_id", "competition"),)

    id: Mapped[str] = _id()
    save_id: Mapped[str] = _save_fk()
    competition: Mapped[str] = mapped_column(String(300), nullable=False)
    level: Mapped[int] = mapped_column(Integer, nullable=False)
    note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = _created()


class RoleProfile(Base):
    """User-defined attribute profile for a tactical role (no built-in role data)."""

    __tablename__ = "role_profiles"
    __table_args__ = (UniqueConstraint("save_id", "role", "version"),)

    id: Mapped[str] = _id()
    save_id: Mapped[str] = _save_fk()
    role: Mapped[str] = mapped_column(String(200), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    # {"attr.<name>": weight}
    attributes: Mapped[dict] = mapped_column(nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = _created()


class VersionedDocument(Base):
    """Append-only versioned JSON documents per save.

    kind: sporting_identity | strategic_plan | squad_requirements | tactical_setup
    The newest version of a kind is the current one; older ones are history.
    """

    __tablename__ = "versioned_documents"
    __table_args__ = (UniqueConstraint("save_id", "kind", "name", "version"),)

    id: Mapped[str] = _id()
    save_id: Mapped[str] = _save_fk()
    kind: Mapped[str] = mapped_column(String(40), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False, default="default")
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    body: Mapped[dict] = mapped_column(nullable=False)
    change_reason: Mapped[str | None] = mapped_column(Text)
    author: Mapped[str] = mapped_column(String(20), nullable=False, default="user")
    game_date: Mapped[date | None] = mapped_column(Date)
    created_at: Mapped[datetime] = _created()


# ------------------------------------------------------------- decisions & memory


class Recommendation(Base):
    __tablename__ = "recommendations"

    id: Mapped[str] = _id()
    save_id: Mapped[str] = _save_fk()
    topic: Mapped[str] = mapped_column(String(60), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    problem: Mapped[str | None] = mapped_column(Text)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    alternatives: Mapped[list] = mapped_column(nullable=False, default=list)
    risks: Mapped[list] = mapped_column(nullable=False, default=list)
    expected_benefits: Mapped[list] = mapped_column(nullable=False, default=list)
    confidence: Mapped[str] = mapped_column(String(10), nullable=False)
    confidence_reasons: Mapped[list] = mapped_column(nullable=False, default=list)
    evidence: Mapped[list] = mapped_column(nullable=False, default=list)
    related_player_ids: Mapped[list] = mapped_column(nullable=False, default=list)
    methodology_version: Mapped[str] = mapped_column(String(40), nullable=False)
    game_date: Mapped[date | None] = mapped_column(Date)
    author: Mapped[str] = mapped_column(String(20), nullable=False, default="assistant")
    conversation_id: Mapped[str | None] = mapped_column(String(32))
    created_at: Mapped[datetime] = _created()


class RecommendationEvent(Base):
    """Status history of a recommendation (open, accepted, rejected, ...)."""

    __tablename__ = "recommendation_events"

    id: Mapped[str] = _id()
    save_id: Mapped[str] = _save_fk()
    recommendation_id: Mapped[str] = mapped_column(
        ForeignKey("recommendations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = _created()


class Decision(Base):
    __tablename__ = "decisions"

    id: Mapped[str] = _id()
    save_id: Mapped[str] = _save_fk()
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    category: Mapped[str] = mapped_column(String(40), nullable=False)
    # ai_accepted | ai_modified | ai_rejected | independent
    origin: Mapped[str] = mapped_column(String(20), nullable=False)
    is_retroactive: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    recommendation_id: Mapped[str | None] = mapped_column(ForeignKey("recommendations.id"))
    decided_on: Mapped[date | None] = mapped_column(Date)
    period_label: Mapped[str | None] = mapped_column(String(100))
    related_player_ids: Mapped[list] = mapped_column(nullable=False, default=list)
    related_objective_ids: Mapped[list] = mapped_column(nullable=False, default=list)
    created_at: Mapped[datetime] = _created()

    entries: Mapped[list[DecisionEntry]] = relationship(
        back_populates="decision", order_by="DecisionEntry.created_at"
    )


class DecisionEntry(Base):
    """One lifecycle stage record. Append-only; corrections supersede."""

    __tablename__ = "decision_entries"

    id: Mapped[str] = _id()
    save_id: Mapped[str] = _save_fk()
    decision_id: Mapped[str] = mapped_column(
        ForeignKey("decisions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    stage: Mapped[str] = mapped_column(String(30), nullable=False)
    content: Mapped[dict] = mapped_column(nullable=False)
    author: Mapped[str] = mapped_column(String(20), nullable=False)
    supersedes_id: Mapped[str | None] = mapped_column(ForeignKey("decision_entries.id"))
    methodology_version: Mapped[str | None] = mapped_column(String(40))
    game_date: Mapped[date | None] = mapped_column(Date)
    created_at: Mapped[datetime] = _created()

    decision: Mapped[Decision] = relationship(back_populates="entries")


class Priority(Base):
    __tablename__ = "priorities"

    id: Mapped[str] = _id()
    save_id: Mapped[str] = _save_fk()
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    category: Mapped[str] = mapped_column(String(40), nullable=False)
    severity: Mapped[str] = mapped_column(String(10), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="open")
    source: Mapped[str] = mapped_column(String(20), nullable=False)  # user|monitor|assistant
    dedupe_key: Mapped[str | None] = mapped_column(String(300), index=True)
    evidence: Mapped[dict] = mapped_column(nullable=False, default=dict)
    evidence_hash: Mapped[str | None] = mapped_column(String(64))
    diagnosis: Mapped[str | None] = mapped_column(Text)
    decision_id: Mapped[str | None] = mapped_column(ForeignKey("decisions.id"))
    created_at: Mapped[datetime] = _created()
    updated_at: Mapped[datetime] = _created()


class PriorityEvent(Base):
    __tablename__ = "priority_events"

    id: Mapped[str] = _id()
    save_id: Mapped[str] = _save_fk()
    priority_id: Mapped[str] = mapped_column(
        ForeignKey("priorities.id", ondelete="CASCADE"), nullable=False, index=True
    )
    change: Mapped[dict] = mapped_column(nullable=False)
    author: Mapped[str] = mapped_column(String(20), nullable=False)
    created_at: Mapped[datetime] = _created()


# ---------------------------------------------------------------------- scouting


class ScoutingMark(Base):
    """The user's label for a player on the scouting list (target / watch /
    discarded / cleared) with an optional note. Append-only: the current
    label is the latest row; earlier rows are the history."""

    __tablename__ = "scouting_marks"
    __table_args__ = (Index("ix_scouting_marks_save_player", "save_id", "player_id", "created_at"),)

    id: Mapped[str] = _id()
    save_id: Mapped[str] = _save_fk()
    player_id: Mapped[str] = mapped_column(ForeignKey("players.id", ondelete="CASCADE"), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = _created()


# --------------------------------------------------------------------- assistant


class Conversation(Base):
    __tablename__ = "conversations"

    id: Mapped[str] = _id()
    save_id: Mapped[str] = _save_fk()
    title: Mapped[str | None] = mapped_column(String(300))
    provider: Mapped[str | None] = mapped_column(String(40))
    created_at: Mapped[datetime] = _created()


class ConversationMessage(Base):
    __tablename__ = "conversation_messages"

    id: Mapped[str] = _id()
    save_id: Mapped[str] = _save_fk()
    conversation_id: Mapped[str] = mapped_column(
        ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    seq: Mapped[int] = mapped_column(Integer, nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False)  # user | assistant
    # provider-neutral blocks: text, tool_call, tool_result, provider_opaque
    blocks: Mapped[list] = mapped_column(nullable=False)
    validation: Mapped[dict | None] = mapped_column()
    created_at: Mapped[datetime] = _created()


class ToolCallRecord(Base):
    __tablename__ = "tool_call_records"

    id: Mapped[str] = _id()
    save_id: Mapped[str] = _save_fk()
    conversation_id: Mapped[str] = mapped_column(
        ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    tool_name: Mapped[str] = mapped_column(String(100), nullable=False)
    tool_input: Mapped[dict] = mapped_column(nullable=False)
    output: Mapped[dict | None] = mapped_column()
    error: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = _created()
