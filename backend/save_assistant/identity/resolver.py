"""Player identity resolution (ADR-0004).

Outcomes per row:
- ``matched``  : an alias with the same key exists in this save -> same player
- ``new``      : no alias and no plausible namesake -> new player
- ``review``   : a player with the same normalised name exists under a
                 different key -> a human decides; nothing is merged
- ``rejected`` : identity fields are missing
"""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from save_assistant.ingestion.mapping import IdentitySpec
from save_assistant.persistence.models import PlayerAlias


def normalize_name(name: str) -> str:
    decomposed = unicodedata.normalize("NFKD", name)
    stripped = "".join(c for c in decomposed if not unicodedata.combining(c))
    return " ".join(stripped.casefold().split())


@dataclass
class Resolution:
    outcome: str  # matched | new | review | rejected
    alias_kind: str
    alias_key: str | None
    normalized_name: str | None
    player_id: str | None = None
    candidates: list[str] | None = None
    reason: str | None = None


def identity_key(spec: IdentitySpec, values: dict) -> tuple[str | None, list[str]]:
    missing = [f for f in spec.fields if values.get(f) in (None, "")]
    if missing:
        return None, missing
    if spec.strategy == "source_uid":
        return str(values["source_uid"]).strip(), []
    parts = []
    for f in spec.fields:
        v = values[f]
        parts.append(normalize_name(str(v)) if isinstance(v, str) else str(v))
    return "|".join(parts), []


def resolve(session: Session, save_id: str, spec: IdentitySpec, values: dict) -> Resolution:
    kind = spec.strategy
    name = values.get("name")
    norm = normalize_name(name) if isinstance(name, str) and name.strip() else None
    key, missing = identity_key(spec, values)
    if key is None:
        return Resolution(
            "rejected", kind, None, norm, reason=f"Missing identity field(s): {missing}"
        )
    alias = session.scalars(
        select(PlayerAlias).where(
            PlayerAlias.save_id == save_id, PlayerAlias.kind == kind, PlayerAlias.key == key
        )
    ).first()
    if alias:
        return Resolution("matched", kind, key, norm, player_id=alias.player_id)
    if kind == "composite" and norm:
        namesakes = session.scalars(
            select(PlayerAlias.player_id).where(
                PlayerAlias.save_id == save_id,
                PlayerAlias.kind == kind,
                PlayerAlias.normalized_name == norm,
            )
        ).all()
        if namesakes:
            return Resolution(
                "review",
                kind,
                key,
                norm,
                candidates=sorted(set(namesakes)),
                reason=(
                    "A player with the same name exists with different identity details "
                    "(could be a namesake or changed data)."
                ),
            )
    return Resolution("new", kind, key, norm)
