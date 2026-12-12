from datetime import date

import pytest

from save_assistant.core.errors import ValidationFailed
from save_assistant.ingestion import service
from save_assistant.intelligence import snapshots as S
from save_assistant.memory import (
    decisions,
    documents,
    monitor,
    priorities,
    recommendations,
    retrieval,
)
from tests.tokens import UID_MAPPING, import_table, row, table


def _rec(session, save_id, **kw):
    base = dict(topic="recruitment", summary="s", rationale="r", confidence="moderate",
                confidence_reasons=["reason"], evidence=["e"])
    return recommendations.create(session, save_id, **{**base, **kw})


def test_documents_are_versioned_not_overwritten(session, save):
    documents.create_version(session, save.id, "strategic_plan", {"objectives": []})
    documents.create_version(session, save.id, "strategic_plan",
                             {"objectives": [{"id": "o1", "horizon": "long", "description": "d"}]},
                             change_reason="new ambition")
    hist = documents.history(session, save.id, "strategic_plan")
    assert [d.version for d in hist] == [1, 2] and hist[0].body["objectives"] == []
    with pytest.raises(ValidationFailed):
        documents.create_version(session, save.id, "strategic_plan",
                                 {"objectives": [{"id": "o", "horizon": "nope", "description": "d"}]})


def test_decision_origins_and_lifecycle(session, save):
    with pytest.raises(ValidationFailed):
        decisions.create_decision(session, save.id, title="t", category="other", origin="ai_accepted",
                                  human_decision={"decision": "d"})
    d = decisions.create_decision(session, save.id, title="t", category="other", origin="independent",
                                  human_decision={"decision": "d"}, is_retroactive=True)
    assert decisions.decision_to_dict(d)["entries"][0]["content"]["justification"] is None  # optional
    rec = _rec(session, save.id)
    d2 = decisions.create_decision(session, save.id, title="t2", category="transfer_in", origin="ai_rejected",
                                   recommendation_id=rec.id, human_decision={"decision": "other"})
    assert recommendations.status_of(session, save.id, rec.id) == "rejected"
    e = decisions.add_entry(session, save.id, d2.id, "outcome_evaluation", {
        "observed_outcome": "o", "decision_quality": "good", "decision_quality_rationale": "x",
        "outcome_quality": "poor", "external_circumstances": ["injury"]})
    decisions.add_entry(session, save.id, d2.id, "outcome_evaluation", {
        "observed_outcome": "o2", "decision_quality": "reasonable", "decision_quality_rationale": "y",
        "outcome_quality": "poor"}, supersedes_id=e.id)
    session.refresh(d2)
    out = decisions.decision_to_dict(d2)
    assert [x["superseded"] for x in out["entries"] if x["stage"] == "outcome_evaluation"] == [True, False]
    with pytest.raises(ValidationFailed):
        decisions.add_entry(session, save.id, d2.id, "outcome_evaluation", {"observed_outcome": "x"})


def test_recommendation_requires_evidence(session, save):
    with pytest.raises(ValidationFailed):
        _rec(session, save.id, evidence=[])
    with pytest.raises(ValidationFailed):
        _rec(session, save.id, confidence="certain")


def test_monitor_deduplicates(session, save, cfg):
    service.create_mapping(session, UID_MAPPING)
    import_table(session, save.id, table([row(1, end="2030-01-20"), row(2, end="2035-01-01")]), day=date(2030, 1, 1))
    documents.create_version(session, save.id, "squad_requirements", {"min_players_per_group": {"GK": 1}})
    first = monitor.run(session, save.id, cfg)
    assert first["created"] == 2
    again = monitor.run(session, save.id, cfg)
    assert again["created"] == 0 and again["unchanged"] == 2
    p = next(p for p in priorities.list_priorities(session, save.id) if p.category == "contract")
    assert p.severity == "high"
    priorities.update(session, save.id, p.id, author="user", status="dismissed")
    assert monitor.run(session, save.id, cfg)["created"] == 0  # same evidence stays dismissed


def test_plan_consistency_and_retrieval(session, save, cfg):
    service.create_mapping(session, UID_MAPPING)
    import_table(session, save.id, table([row(1, end="2030-02-01")]), day=date(2030, 1, 1))
    pid = next(iter(S.current_squad(session, save.id)))
    documents.create_version(session, save.id, "strategic_plan", {
        "indispensable_player_ids": [pid], "available_for_sale_player_ids": [pid]})
    from save_assistant.memory.consistency import check_plan
    types = {f["type"] for f in check_plan(session, save.id, cfg)["findings"]}
    assert types == {"contradiction", "contract_risk"}
    decisions.create_decision(session, save.id, title="t", category="contract_renewal", origin="independent",
                              human_decision={"decision": "d"}, related_player_ids=[pid])
    decisions.create_decision(session, save.id, title="u", category="tactical_change", origin="independent",
                              human_decision={"decision": "d"})
    r = retrieval.retrieve(session, save.id, topic="contracts")
    assert [d["title"] for d in r["decisions"]] == ["t"]
    r = retrieval.retrieve(session, save.id, player_ids=[pid])
    assert len(r["decisions"]) == 1
    ctx = retrieval.club_context(session, save.id)
    assert ctx["current_squad_size"] == 1 and ctx["strategic_plan"]["version"] == 1
