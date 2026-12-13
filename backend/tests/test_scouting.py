"""Scouting list over the two real FM27 exports (squad + recruitment)."""

from datetime import date
from pathlib import Path

import pytest

from save_assistant.core.errors import ValidationFailed
from save_assistant.ingestion import service
from save_assistant.intelligence import scouting

REAL = Path(__file__).parent / "fixtures" / "real"
pytestmark = pytest.mark.skipif(not (REAL / "fm27_pt_plantel_equipa_principal.csv").exists(), reason="real fixtures absent")


@pytest.fixture
def loaded(session, save):
    service.ensure_builtin_mappings(session)
    for stem, scope in (("fm27_pt_plantel_equipa_principal", "own_squad"), ("fm27_pt_recrutamento_base_de_dados", "scouting")):
        content = (REAL / f"{stem}.csv").read_bytes()
        batch, _ = service.receive(session, save.id, filename=stem, content=content, scope=scope,
                                   max_bytes=len(content) + 1, game_date=date(2026, 7, 1))
        service.apply(session, save.id, batch.id)
    return save


def test_lists_scouted_players_with_export_values(session, loaded):
    out = scouting.scouting_list(session, loaded.id)
    by = {r["name"]: r for r in out["players"]}
    # Recruitment file line 2: ;Pedro Lima;BRA;São Paulo;D/DA (D);19;5;4,5;;22M € - 26M €;9,75m € - 11m € p/s;17;Completa
    p = by["Pedro Lima"]
    assert (p["age"], p["club"], p["current_stars"], p["potential_stars"]) == (19, "São Paulo", 5, 4.5)
    assert p["market_value"] == {"min": 22_000_000, "max": 26_000_000}
    assert p["recommendation"] == 17 and p["knowledge"] == "Completa" and p["mark"] is None
    assert out["squad_size"] == 39 and out["fields_present"]["current_stars"]


def test_squad_players_are_not_listed_and_baseline_uses_squad_opinion(session, loaded):
    out = scouting.scouting_list(session, loaded.id)
    assert "Jemmes" not in {r["name"] for r in out["players"]}  # own squad
    cb = out["squad_baseline"]["CB"]
    assert cb["count"] == 7 and cb["best_potential_stars"] == 5 and "Jemmes" in cb["best_players"]
    for r in out["players"]:
        for g in r["above_squad_best_in"]:
            assert r["potential_stars"] > out["squad_baseline"][g]["best_potential_stars"]


def test_marks_are_append_only_and_latest_wins(session, loaded):
    pid = next(r["player_id"] for r in scouting.scouting_list(session, loaded.id)["players"] if r["name"] == "Pedro Lima")
    scouting.set_mark(session, loaded.id, pid, "watch", "ver mais jogos")
    scouting.set_mark(session, loaded.id, pid, "target", "  ")
    row = next(r for r in scouting.scouting_list(session, loaded.id)["players"] if r["player_id"] == pid)
    assert row["mark"]["status"] == "target" and row["mark"]["note"] is None
    assert [m["status"] for m in scouting.mark_history(session, loaded.id, pid)] == ["watch", "target"]
    scouting.set_mark(session, loaded.id, pid, "none", None)
    assert next(r for r in scouting.scouting_list(session, loaded.id)["players"] if r["player_id"] == pid)["mark"] is None
    with pytest.raises(ValidationFailed):
        scouting.set_mark(session, loaded.id, pid, "buy", None)


def test_quick_import_recognises_format_scope_and_applies(session, save):
    service.ensure_builtin_mappings(session)
    content = (REAL / "fm27_pt_plantel_equipa_principal.csv").read_bytes()
    batch, dup = service.quick_import(session, save.id, filename="plantel.csv", content=content,
                                      max_bytes=len(content) + 1, game_date=date(2026, 7, 1))
    assert (batch.status, batch.scope, batch.report["imported"], dup) == ("imported", "own_squad", 39, False)
    again, dup = service.quick_import(session, save.id, filename="plantel.csv", content=content,
                                      max_bytes=len(content) + 1, game_date=date(2026, 7, 1))
    assert dup and again.id == batch.id


def test_quick_import_asks_for_scope_when_format_unknown(session, save):
    content = b"Nome;Idade\nFulano;20\n"
    with pytest.raises(ValidationFailed):
        service.quick_import(session, save.id, filename="x.csv", content=content, max_bytes=999,
                             game_date=date(2026, 7, 1))
    batch, _ = service.quick_import(session, save.id, filename="x.csv", content=content, max_bytes=999,
                                    game_date=date(2026, 7, 1), scope="other")
    assert batch.status == "profiled"
