"""Club Priorities & Action Board. Every change is an event (history kept)."""

from __future__ import annotations

import hashlib
import json

from sqlalchemy.orm import Session

from save_assistant.core.clock import utcnow
from save_assistant.core.errors import ValidationFailed
from save_assistant.core.i18n import tr
from save_assistant.persistence.models import Priority, PriorityEvent
from save_assistant.persistence.repo import get_owned, require_save, scoped

SEVERITIES = {"high", "medium", "low"}
STATUSES = {"open", "in_progress", "resolved", "dismissed"}
OPEN = {"open", "in_progress"}


def evidence_hash(evidence: dict) -> str:
    return hashlib.sha256(json.dumps(evidence, sort_keys=True, default=str).encode()).hexdigest()


def create(
    session: Session, save_id: str, *, title: str, category: str, severity: str, source: str,
    evidence: dict, diagnosis: str | None = None, dedupe_key: str | None = None,
) -> Priority:
    require_save(session, save_id)
    if severity not in SEVERITIES:
        raise ValidationFailed(tr("severity must be one of {options}", options=sorted(SEVERITIES)))
    p = Priority(
        save_id=save_id, title=title, category=category, severity=severity, source=source,
        evidence=evidence, evidence_hash=evidence_hash(evidence), diagnosis=diagnosis,
        dedupe_key=dedupe_key,
    )
    session.add(p)
    session.flush()
    session.add(PriorityEvent(save_id=save_id, priority_id=p.id, change={"created": True}, author=source))
    session.flush()
    return p


def update(session: Session, save_id: str, priority_id: str, *, author: str, **changes) -> Priority:
    p = get_owned(session, Priority, save_id, priority_id)
    allowed = {"severity", "status", "title", "diagnosis", "decision_id", "evidence"}
    bad = set(changes) - allowed
    if bad:
        raise ValidationFailed(tr("Cannot change {fields}", fields=sorted(bad)))
    if "severity" in changes and changes["severity"] not in SEVERITIES:
        raise ValidationFailed(tr("invalid severity"))
    if "status" in changes and changes["status"] not in STATUSES:
        raise ValidationFailed(tr("invalid status"))
    diff = {}
    for k, v in changes.items():
        if v is None:
            continue
        old = getattr(p, k)
        if old != v:
            diff[k] = {"from": old, "to": v}
            setattr(p, k, v)
    if "evidence" in diff:
        p.evidence_hash = evidence_hash(p.evidence)
        diff["evidence"] = {"changed": True}
    if diff:
        p.updated_at = utcnow()
        session.add(PriorityEvent(save_id=save_id, priority_id=p.id, change=diff, author=author))
    session.flush()
    return p


def to_dict(session: Session, p: Priority) -> dict:
    events = session.scalars(
        scoped(PriorityEvent, p.save_id).where(PriorityEvent.priority_id == p.id).order_by(PriorityEvent.created_at)
    )
    return {
        "id": p.id, "title": p.title, "category": p.category, "severity": p.severity,
        "status": p.status, "source": p.source, "dedupe_key": p.dedupe_key, "evidence": p.evidence,
        "diagnosis": p.diagnosis, "decision_id": p.decision_id,
        "created_at": p.created_at.isoformat(), "updated_at": p.updated_at.isoformat(),
        "history": [{"change": e.change, "author": e.author, "at": e.created_at.isoformat()} for e in events],
    }


def list_priorities(session: Session, save_id: str, include_closed: bool = False) -> list[Priority]:
    q = scoped(Priority, save_id).order_by(Priority.created_at.desc())
    rows = list(session.scalars(q))
    order = {"high": 0, "medium": 1, "low": 2}
    if not include_closed:
        rows = [r for r in rows if r.status in OPEN]
    return sorted(rows, key=lambda r: (order[r.severity], r.created_at))


def upsert_from_monitor(
    session: Session, save_id: str, *, dedupe_key: str, title: str, category: str,
    severity: str, evidence: dict, diagnosis: str,
) -> tuple[Priority, str]:
    """Create, refresh (evidence changed) or skip. Returns (priority, action)."""
    existing = [
        p for p in session.scalars(scoped(Priority, save_id).where(Priority.dedupe_key == dedupe_key))
    ]
    open_ = [p for p in existing if p.status in OPEN]
    h = evidence_hash(evidence)
    if open_:
        p = open_[0]
        if p.evidence_hash == h:
            return p, "unchanged"
        update(session, save_id, p.id, author="monitor", evidence=evidence, diagnosis=diagnosis)
        return p, "refreshed"
    dismissed_same = [p for p in existing if p.status == "dismissed" and p.evidence_hash == h]
    if dismissed_same:
        return dismissed_same[0], "suppressed_dismissed"
    p = create(session, save_id, title=title, category=category, severity=severity,
               source="monitor", evidence=evidence, diagnosis=diagnosis, dedupe_key=dedupe_key)
    return p, "created"
