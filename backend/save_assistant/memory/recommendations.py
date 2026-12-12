"""Recommendation records: what the assistant (or user) proposed and why."""

from __future__ import annotations

from datetime import date

from sqlalchemy.orm import Session

from save_assistant.analytics.methodology import ALL
from save_assistant.core.errors import ValidationFailed
from save_assistant.core.i18n import tr
from save_assistant.persistence.models import Player, Recommendation, RecommendationEvent
from save_assistant.persistence.repo import get_owned, require_save, scoped

STATUSES = {"open", "accepted", "modified", "rejected", "expired", "withdrawn"}
CONFIDENCE = {"high", "moderate", "low"}


def create(
    session: Session, save_id: str, *, topic: str, summary: str, rationale: str,
    confidence: str, confidence_reasons: list[str], evidence: list,
    problem: str | None = None, alternatives: list | None = None, risks: list | None = None,
    expected_benefits: list | None = None, related_player_ids: list[str] | None = None,
    game_date: date | None = None, author: str = "assistant", conversation_id: str | None = None,
) -> Recommendation:
    require_save(session, save_id)
    if confidence not in CONFIDENCE:
        raise ValidationFailed(tr("confidence must be one of {options}", options=sorted(CONFIDENCE)))
    if not confidence_reasons:
        raise ValidationFailed(tr("confidence_reasons must explain the confidence level"))
    if not evidence:
        raise ValidationFailed(tr("A recommendation must cite evidence"))
    for pid in related_player_ids or []:
        get_owned(session, Player, save_id, pid)
    rec = Recommendation(
        save_id=save_id, topic=topic, summary=summary, problem=problem, rationale=rationale,
        alternatives=alternatives or [], risks=risks or [], expected_benefits=expected_benefits or [],
        confidence=confidence, confidence_reasons=confidence_reasons, evidence=evidence,
        related_player_ids=related_player_ids or [],
        methodology_version=";".join(f"{k}={v}" for k, v in sorted(ALL.items())),
        game_date=game_date, author=author, conversation_id=conversation_id,
    )
    session.add(rec)
    session.flush()
    session.add(RecommendationEvent(save_id=save_id, recommendation_id=rec.id, status="open"))
    session.flush()
    return rec


def set_status(session: Session, save_id: str, rec_id: str, status: str, note: str | None = None):
    if status not in STATUSES:
        raise ValidationFailed(tr("status must be one of {options}", options=sorted(STATUSES)))
    get_owned(session, Recommendation, save_id, rec_id)
    session.add(RecommendationEvent(save_id=save_id, recommendation_id=rec_id, status=status, note=note))
    session.flush()


def status_of(session: Session, save_id: str, rec_id: str) -> str:
    ev = session.scalars(
        scoped(RecommendationEvent, save_id)
        .where(RecommendationEvent.recommendation_id == rec_id)
        .order_by(RecommendationEvent.created_at.desc(), RecommendationEvent.id.desc())
    ).first()
    return ev.status if ev else "open"


def history(session: Session, save_id: str, rec_id: str) -> list[dict]:
    return [
        {"status": e.status, "note": e.note, "at": e.created_at.isoformat()}
        for e in session.scalars(
            scoped(RecommendationEvent, save_id)
            .where(RecommendationEvent.recommendation_id == rec_id)
            .order_by(RecommendationEvent.created_at)
        )
    ]


def to_dict(session: Session, rec: Recommendation) -> dict:
    return {
        "id": rec.id, "topic": rec.topic, "summary": rec.summary, "problem": rec.problem,
        "rationale": rec.rationale, "alternatives": rec.alternatives, "risks": rec.risks,
        "expected_benefits": rec.expected_benefits, "confidence": rec.confidence,
        "confidence_reasons": rec.confidence_reasons, "evidence": rec.evidence,
        "related_player_ids": rec.related_player_ids, "methodology_version": rec.methodology_version,
        "game_date": rec.game_date.isoformat() if rec.game_date else None, "author": rec.author,
        "status": status_of(session, rec.save_id, rec.id),
        "status_history": history(session, rec.save_id, rec.id),
        "created_at": rec.created_at.isoformat(),
    }


def list_recs(session: Session, save_id: str, status: str | None = None) -> list[dict]:
    recs = session.scalars(scoped(Recommendation, save_id).order_by(Recommendation.created_at.desc()))
    out = [to_dict(session, r) for r in recs]
    return [r for r in out if status is None or r["status"] == status]
