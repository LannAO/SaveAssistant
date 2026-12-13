"""Import pipeline.

1. ``receive``: validate, hash, de-duplicate, decode, read table, profile.
   Works on any real CSV, without a mapping, so new formats can be documented.
2. ``apply``: convert rows with a mapping, resolve identity, persist snapshots,
   record every problem as an ImportIssue, write the import report.

Nothing is silently dropped: each data row ends in exactly one of
imported / rejected / queued_for_review, and the report says which and why.
"""

from __future__ import annotations

import json
from collections import Counter
from datetime import date
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from save_assistant.core.clock import utcnow
from save_assistant.core.errors import Conflict, NotFound, ValidationFailed
from save_assistant.core.i18n import tr
from save_assistant.identity.resolver import normalize_name, resolve
from save_assistant.ingestion import files
from save_assistant.ingestion.mapping import MappingDefinition
from save_assistant.ingestion.profile import profile_table
from save_assistant.ingestion.values import ValueError_, convert
from save_assistant.persistence.models import (
    IdentityReview,
    ImportBatch,
    ImportIssue,
    Player,
    PlayerAlias,
    PlayerSnapshot,
    SchemaMapping,
)
from save_assistant.persistence.repo import get_owned, require_save, scoped

SCOPES = {"own_squad", "scouting", "other"}


# ------------------------------------------------------------------- mappings


def create_mapping(session: Session, definition: dict) -> SchemaMapping:
    parsed = MappingDefinition.model_validate(definition)
    latest = session.scalars(
        select(SchemaMapping)
        .where(SchemaMapping.name == parsed.name)
        .order_by(SchemaMapping.version.desc())
    ).first()
    version = (latest.version + 1) if latest else 1
    if latest:
        latest.is_active = False
    mapping = SchemaMapping(
        name=parsed.name,
        version=version,
        description=parsed.description,
        definition=parsed.model_dump(mode="json"),
        is_active=True,
    )
    session.add(mapping)
    session.flush()
    return mapping


BUILTIN_DIR = Path(__file__).resolve().parent / "builtin_mappings"


def builtin_definitions() -> list[dict]:
    """Mappings shipped with the app, each written from a real export."""
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(BUILTIN_DIR.glob("*.json"))]


def ensure_builtin_mappings(session: Session) -> list[SchemaMapping]:
    """Install the shipped mappings. Idempotent: a mapping whose exact
    definition is already stored (any version) is left alone; a changed
    definition becomes a new active version, older versions stay in history."""
    created = []
    for definition in builtin_definitions():
        normalized = MappingDefinition.model_validate(definition).model_dump(mode="json")
        stored = session.scalars(select(SchemaMapping).where(SchemaMapping.name == normalized["name"]))
        if any(m.definition == normalized for m in stored):
            continue
        created.append(create_mapping(session, definition))
    return created


def list_mappings(session: Session, active_only: bool = False) -> list[SchemaMapping]:
    q = select(SchemaMapping).order_by(SchemaMapping.name, SchemaMapping.version)
    if active_only:
        q = q.where(SchemaMapping.is_active.is_(True))
    return list(session.scalars(q))


def matching_mappings(session: Session, header: list[str]) -> list[SchemaMapping]:
    out = []
    for m in list_mappings(session, active_only=True):
        if MappingDefinition.model_validate(m.definition).matches(header):
            out.append(m)
    return out


# -------------------------------------------------------------------- receive


def receive(
    session: Session,
    save_id: str,
    *,
    filename: str,
    content: bytes,
    scope: str,
    max_bytes: int,
    label: str | None = None,
    game_date: date | None = None,
    encoding: str | None = None,
    delimiter: str | None = None,
) -> tuple[ImportBatch, bool]:
    """Store and profile an uploaded file. Returns (batch, is_duplicate)."""
    require_save(session, save_id)
    if scope not in SCOPES:
        raise ValidationFailed(tr("scope must be one of {options}", options=sorted(SCOPES)))
    if len(content) > max_bytes:
        raise ValidationFailed(tr("File exceeds the {limit} byte limit", limit=max_bytes))
    digest = files.sha256(content)
    existing = session.scalars(
        scoped(ImportBatch, save_id).where(ImportBatch.sha256 == digest)
    ).first()
    if existing:
        return existing, True

    decoded = files.decode(content, encoding)
    table = files.read_table(decoded.text, delimiter)
    batch = ImportBatch(
        save_id=save_id,
        filename=filename[:500],
        sha256=digest,
        size_bytes=len(content),
        content=content,
        container_type="csv",
        encoding=decoded.encoding,
        delimiter=table.delimiter,
        header=table.header,
        row_count=len(table.rows),
        profile=profile_table(table.header, table.rows),
        scope=scope,
        label=label,
        game_date=game_date,
        status="profiled",
    )
    session.add(batch)
    session.flush()
    for w in decoded.warnings:
        _issue(session, batch, None, None, "warning", "encoding_fallback", w)
    for line, problem in table.shape_problems:
        _issue(session, batch, line, None, "error", "row_shape", problem)
    candidates = matching_mappings(session, table.header)
    batch.report = {
        "stage": "profiled",
        "candidate_mappings": [{"id": m.id, "name": m.name, "version": m.version} for m in candidates],
        "warnings": list(decoded.warnings),
        "shape_problems": len(table.shape_problems),
    }
    return batch, False


def _issue(session, batch, row, column, severity, code, message, raw=None):
    session.add(
        ImportIssue(
            save_id=batch.save_id,
            batch_id=batch.id,
            row_number=row,
            column=column,
            severity=severity,
            code=code,
            message=message,
            raw_value=raw,
        )
    )


# ---------------------------------------------------------------------- apply


def apply(
    session: Session,
    save_id: str,
    batch_id: str,
    *,
    mapping_id: str | None = None,
    game_date: date | None = None,
) -> ImportBatch:
    batch = get_owned(session, ImportBatch, save_id, batch_id)
    if batch.status == "imported":
        raise Conflict(tr("This import has already been applied; snapshots are append-only."))
    game_date = game_date or batch.game_date
    if game_date is None:
        raise ValidationFailed(tr("An in-game date is required to import snapshots."))
    if mapping_id:
        mapping = session.get(SchemaMapping, mapping_id)
        if mapping is None:
            raise NotFound(tr("Mapping {id} not found", id=mapping_id))
    else:
        candidates = matching_mappings(session, batch.header or [])
        if len(candidates) != 1:
            raise ValidationFailed(
                tr("Choose a mapping explicitly: none matches this header.") if not candidates
                else tr("Choose a mapping explicitly: several match.")
            )
        mapping = candidates[0]
    definition = MappingDefinition.model_validate(mapping.definition)
    if not definition.matches(batch.header or []):
        if definition.header_mode == "by_position":
            raise ValidationFailed(tr(
                "Mapping does not fit this file: it reads columns by position and requires the exact header line it was written for."))
        missing = sorted(set(definition.required_headers) - set(batch.header or []))
        raise ValidationFailed(tr("Mapping does not fit this file; missing headers {missing}", missing=missing))

    table = files.read_table(files.decode(batch.content, batch.encoding).text, batch.delimiter)
    header = table.header
    index = definition.column_index(header)
    keys = definition.raw_keys(header)
    mapped_positions = set(index.values())
    unmapped = [keys[i] for i in range(len(header)) if i not in mapped_positions]
    absent = [c.header for c in definition.columns if c.header not in index]

    counts = Counter()
    issue_codes = Counter()
    seen_keys: dict[str, int] = {}
    new_player_ids: list[str] = []
    shape_bad_lines = {line for line, _ in table.shape_problems if line != 1}

    for row, line in zip(table.rows, table.line_numbers, strict=True):
        raw = {k: (row[i] if i < len(row) else "") for i, k in enumerate(keys)}
        if line in shape_bad_lines:
            counts["rejected"] += 1
            issue_codes["row_shape"] += 1
            continue  # already recorded at receive time
        values: dict = {}
        row_errors: list[tuple[str, str, str, str]] = []
        for col in definition.columns:
            if col.header not in index:
                continue
            pos = index[col.header]
            cell = row[pos] if pos < len(row) else ""
            try:
                values[col.field] = convert(cell, col, definition)
            except ValueError_ as exc:
                values[col.field] = None
                row_errors.append((col.header, exc.code, exc.message, cell))
        identity_failed = False
        for header_name, code, message, cell in row_errors:
            col = next(c for c in definition.columns if c.header == header_name)
            fatal = col.field in definition.identity.fields or col.required
            identity_failed |= fatal
            _issue(
                session, batch, line, header_name, "error" if fatal else "warning", code,
                message + ("" if fatal else tr(" — stored as missing; raw text kept")), cell,
            )
            issue_codes[code] += 1
        for col in definition.columns:
            if col.required and col.header in index and values.get(col.field) is None:
                if not any(e[0] == col.header for e in row_errors):
                    _issue(session, batch, line, col.header, "error", "required_missing",
                           tr("Required value is missing"))
                    issue_codes["required_missing"] += 1
                    identity_failed = True
        if identity_failed:
            counts["rejected"] += 1
            continue

        res = resolve(session, save_id, definition.identity, values)
        if res.outcome == "rejected":
            _issue(session, batch, line, None, "error", "identity_missing", res.reason or "")
            issue_codes["identity_missing"] += 1
            counts["rejected"] += 1
            continue
        if res.alias_key in seen_keys:
            _issue(
                session, batch, line, None, "error", "duplicate_in_file",
                tr("Same identity as line {line} in this file; not imported.", line=seen_keys[res.alias_key]),
            )
            issue_codes["duplicate_in_file"] += 1
            counts["rejected"] += 1
            continue
        seen_keys[res.alias_key] = line

        if res.outcome == "review":
            session.add(
                IdentityReview(
                    save_id=save_id, batch_id=batch.id, row_number=line, reason=res.reason or "",
                    observed={"values": values, "raw": raw}, alias_kind=res.alias_kind,
                    alias_key=res.alias_key, candidate_player_ids=res.candidates or [],
                )
            )
            counts["queued_for_review"] += 1
            continue

        if res.outcome == "new":
            player = Player(save_id=save_id, display_name=values.get("name") or "?")
            session.add(player)
            session.flush()
            session.add(
                PlayerAlias(
                    save_id=save_id, player_id=player.id, kind=res.alias_kind, key=res.alias_key,
                    normalized_name=res.normalized_name, first_batch_id=batch.id,
                )
            )
            session.flush()
            player_id = player.id
            new_player_ids.append(player_id)
            counts["new_players"] += 1
        else:
            player_id = res.player_id
            counts["matched_players"] += 1
        session.add(
            PlayerSnapshot(
                save_id=save_id, player_id=player_id, batch_id=batch.id, scope=batch.scope,
                game_date=game_date, row_number=line, data=values, raw=raw,
            )
        )
        counts["imported"] += 1

    batch.status = "imported"
    batch.mapping_id = mapping.id
    batch.game_date = game_date
    batch.imported_at = utcnow()
    batch.report = {
        "stage": "imported",
        "mapping": {"id": mapping.id, "name": mapping.name, "version": mapping.version},
        "rows_in_file": len(table.rows),
        "imported": counts["imported"],
        "rejected": counts["rejected"],
        "queued_for_review": counts["queued_for_review"],
        "new_players": counts["new_players"],
        "matched_players": counts["matched_players"],
        "issues_by_code": dict(issue_codes),
        "unmapped_headers": unmapped,
        "mapped_headers_absent": absent,
    }
    session.flush()
    return batch


def quick_import(
    session: Session, save_id: str, *, filename: str, content: bytes, max_bytes: int,
    game_date: date, scope: str | None = None,
) -> tuple[ImportBatch, bool]:
    """One step: recognise the file by its header, take the scope the format
    declares (unless the user chose one), and apply it when exactly one
    mapping fits. Otherwise the batch stays profiled for manual mapping."""
    require_save(session, save_id)
    if scope is None:
        table = files.read_table(files.decode(content).text)
        found = matching_mappings(session, table.header)
        scopes = {MappingDefinition.model_validate(m.definition).default_scope for m in found}
        if len(found) == 1 and None not in scopes:
            scope = scopes.pop()
        else:
            raise ValidationFailed(tr("This file's format is not recognised automatically: choose what it contains (own squad, scouting or other)."))
    batch, dup = receive(session, save_id, filename=filename, content=content, scope=scope,
                         max_bytes=max_bytes, game_date=game_date)
    if batch.status == "profiled" and len(batch.report.get("candidate_mappings", [])) == 1:
        batch = apply(session, save_id, batch.id, game_date=game_date)
    return batch, dup


# ------------------------------------------------------------ identity review


def resolve_review(
    session: Session, save_id: str, review_id: str, *, player_id: str | None, create_new: bool
) -> IdentityReview:
    review = get_owned(session, IdentityReview, save_id, review_id)
    if review.status != "open":
        raise Conflict(tr("This review is already resolved"))
    if create_new == bool(player_id):
        raise ValidationFailed(tr("Give exactly one of player_id or create_new=true"))
    batch = get_owned(session, ImportBatch, save_id, review.batch_id)
    values = review.observed["values"]
    if create_new:
        player = Player(save_id=save_id, display_name=values.get("name") or "?")
        session.add(player)
        session.flush()
        target = player.id
        review.resolution = "new_player"
    else:
        target = get_owned(session, Player, save_id, player_id).id
        review.resolution = "linked"
    session.add(
        PlayerAlias(
            save_id=save_id, player_id=target, kind=review.alias_kind, key=review.alias_key,
            normalized_name=normalize_name(values.get("name") or ""), first_batch_id=batch.id,
        )
    )
    session.add(
        PlayerSnapshot(
            save_id=save_id, player_id=target, batch_id=batch.id, scope=batch.scope,
            game_date=batch.game_date, row_number=review.row_number, data=values,
            raw=review.observed["raw"],
        )
    )
    review.status = "resolved"
    review.resolved_player_id = target
    review.resolved_at = utcnow()
    session.flush()
    return review


def issues_for(session: Session, save_id: str, batch_id: str) -> list[ImportIssue]:
    get_owned(session, ImportBatch, save_id, batch_id)
    return list(
        session.scalars(
            scoped(ImportIssue, save_id)
            .where(ImportIssue.batch_id == batch_id)
            .order_by(ImportIssue.row_number)
        )
    )
