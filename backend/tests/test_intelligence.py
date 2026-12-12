from datetime import date

import pytest

from save_assistant.core.errors import ValidationFailed
from save_assistant.ingestion import service
from save_assistant.intelligence import competition, players, recruitment, squad, tactics
from save_assistant.intelligence import snapshots as S
from save_assistant.persistence.models import CompetitionLevel, RoleProfile
from tests.tokens import UID_MAPPING, import_table, row, table


@pytest.fixture
def loaded(session, save):
    service.create_mapping(session, UID_MAPPING)
    own = [
        row(1, pos='"D (C), DM"', m=200, c=2, w="2k", end="2030-03-01"),
        row(2, pos="ST", m=100, c=4, w="1k", end="2031-06-30"),
        row(3, pos="ST", m=5, c=1, w="-", end="-"),
    ]
    import_table(session, save.id, table(own), day=date(2030, 1, 1))
    scout = [row(10, pos="ST", m=180, c=6, comp="comp-y", age=19, w="500"),
             row(11, pos="ST", m=90, c=0, comp="comp-y", age=30, w="3k")]
    import_table(session, save.id, table(scout), scope="scouting", day=date(2030, 1, 1))
    return {S.player_names(session, save.id, S.latest_snapshots(session, save.id))[k]: k
            for k in S.latest_snapshots(session, save.id)}


def test_squad_overview(session, save, cfg, loaded):
    ov = squad.squad_overview(session, save.id, cfg)
    assert ov["summary"]["count"] == 3
    assert ov["summary"]["players_per_position_group"] == {"CB": 1, "DM": 1, "ST": 2}
    by = {r["name"]: r for r in ov["players"]}
    assert by["label-3"]["sample"]["band"] == "low"
    assert by["label-1"]["days_to_contract_expiry"] == 59


def test_current_squad_drops_players_missing_from_latest_export(session, save, cfg, loaded):
    import_table(session, save.id, table([row(1, pos="DM"), row(2)]), day=date(2030, 2, 1))
    ov = squad.squad_overview(session, save.id, cfg)
    assert {r["name"] for r in ov["players"]} == {"label-1", "label-2"}


def test_depth_requires_configured_requirements(session, save, loaded):
    d = squad.positional_depth(session, save.id, None)
    assert d["shortages"] == [] and not d["requirements_configured"]
    d = squad.positional_depth(session, save.id, {"min_players_per_group": {"ST": 3, "GK": 1}})
    assert {s["group"] for s in d["shortages"]} == {"ST", "GK"}


def test_contracts_and_wages(session, save, loaded):
    c = squad.contract_watch(session, save.id, 365)
    assert [p["name"] for p in c["expiring"]] == ["label-1"]
    assert c["contract_expiry_unknown_for"] == ["label-3"]
    assert c["expiry_before_export_date"] == []
    w = squad.wage_structure(session, save.id)
    assert w["total"] == 3000 and w["players_missing_wage"] == ["label-3"]
    assert w["by_position_group"] == {"CB": 1000.0, "DM": 1000.0, "ST": 1000.0}


def test_performance_table(session, save, cfg, loaded):
    t = squad.performance_table(session, save.id, cfg, group="ST", pool_scope="all")
    by = {r["name"]: r for r in t["rows"]}
    assert by["label-2"]["metrics"]["stat.c"]["value"] == 3.6  # 4 per 100 min
    assert by["label-3"]["metrics"]["stat.c"]["percentile"] is None  # low sample
    assert by["label-10"]["metrics"]["stat.c"]["percentile"] is not None
    assert by["label-2"]["metrics"]["stat.r"]["basis"] == "as_exported"
    assert t["caveats"]  # mixes competitions
    with pytest.raises(ValidationFailed):
        squad.performance_table(session, save.id, cfg, group="ST", metrics=["stat.m"])


def test_recruitment(session, save, cfg, loaded):
    r = recruitment.candidates(session, save.id, cfg, group="ST", max_age=25, sort_by="stat.c")
    assert [c["name"] for c in r["candidates"]] == ["label-10"]
    assert r["excluded"][0]["name"] == "label-11"
    assert r["candidates"][0]["vs_squad"]["stat.c"]["above_squad_best"] is False  # 3.0 vs 3.6


def test_competition_context(session, save, cfg, loaded):
    pid = loaded["label-10"]
    ctx = competition.competition_context(session, save.id, pid, cfg)
    assert not ctx["transferability"]["assessed"]
    session.add_all([CompetitionLevel(save_id=save.id, competition="comp-x", level=1),
                     CompetitionLevel(save_id=save.id, competition="comp-y", level=2)])
    session.flush()
    ctx = competition.competition_context(session, save.id, pid, cfg)
    assert ctx["transferability"]["assessed"] and ctx["transferability"]["level_difference"] == 1


def test_profile_and_compare(session, save, cfg, loaded):
    import_table(session, save.id, table([row(2, a="12"), row(1)]), day=date(2030, 2, 1))
    p = players.player_profile(session, save.id, loaded["label-2"], cfg)
    assert len(p["history"]) == 2
    assert p["development"]["changed"]["attr.a"]["change"] == 2.0
    cmp = players.compare_players(session, save.id, [loaded["label-2"], loaded["label-10"]], cfg)
    assert cmp["caveats"]


def test_tactics(session, save, loaded):
    session.add(RoleProfile(save_id=save.id, role="role-q", version=1, attributes={"attr.a": 1}))
    session.flush()
    body = {"formation": "f", "slots": [
        {"slot_id": "s1", "position": "ST", "role": "role-q", "player_id": loaded["label-2"]},
        {"slot_id": "s2", "position": "D", "side": "C", "player_id": loaded["label-2"]},
        {"slot_id": "s3", "position": "DM"},
    ]}
    a = tactics.analyze(session, save.id, body)
    issues = {i["issue"] for i in a["issues"]}
    assert "no player assigned" in issues
    assert any("several slots" in i for i in issues)
    assert any("not listed for D C" in i for i in issues)
    assert a["slots"][0]["role_profile"]["score"] == 10.0
    wi = tactics.what_if(session, save.id, body, [{"slot_id": "s2", "player_id": loaded["label-1"]}])
    assert any("not listed" in i["issue"] for i in wi["issues_resolved"])


def test_contract_before_export_date_is_data_issue(session, save, cfg):
    from save_assistant.memory import monitor
    service.create_mapping(session, UID_MAPPING)
    import_table(session, save.id, table([row(1, end="2029-12-01")]), day=date(2030, 1, 1))
    c = squad.contract_watch(session, save.id, 365)
    assert c["expiring"] == [] and c["expiry_before_export_date"][0]["days_past"] == 31
    r = monitor.run(session, save.id, cfg)
    assert [a["key"].split(":")[0] for a in r["actions"]] == ["data"]
