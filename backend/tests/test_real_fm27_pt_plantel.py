"""Checks values of the real FM27 (Portuguese) squad export ('Plantel – Equipa
principal', all columns) against the file itself. Skipped if the fixture is
absent. Every expected value is copied from the real file; nothing is invented.
"""

import json
from datetime import date
from pathlib import Path

import pytest
from sqlalchemy import select

from save_assistant.ingestion import service
from save_assistant.persistence.models import PlayerSnapshot

REAL = Path(__file__).parent / "fixtures" / "real"
BASE = REAL / "fm27_pt_plantel_equipa_principal"
pytestmark = pytest.mark.skipif(not BASE.with_suffix(".csv").exists(), reason="real fixture absent")


@pytest.fixture
def imported(session, save):
    # The shipped (built-in) mapping is the one that must recognise the file.
    service.ensure_builtin_mappings(session)
    content = BASE.with_suffix(".csv").read_bytes()
    batch, _ = service.receive(session, save.id, filename="plantel.csv", content=content,
                               scope="own_squad", max_bytes=len(content) + 1)
    assert [c["name"] for c in batch.report["candidate_mappings"]] == ["fm27-pt-plantel-equipa-principal"]
    batch = service.apply(session, save.id, batch.id, game_date=date(2000, 1, 1))
    snaps = {s.data["name"]: s.data for s in session.scalars(select(PlayerSnapshot))}
    return batch, snaps


def test_every_row_imported_and_only_the_unnamed_column_left_unmapped(imported):
    batch, snaps = imported
    rep = batch.report
    assert (rep["rows_in_file"], rep["imported"], rep["rejected"]) == (39, 39, 0)
    assert rep["issues_by_code"] == {}
    assert rep["unmapped_headers"] == ["[228] Col229"]


def test_row_values(imported):
    # Line 2: Les;Jemmes;D (C);25;5;1,8M €;...;0 (1);0;0;6,90;...;3 semanas;29;15;...
    #         ...;Brasil;1,90 m;31/12/2030;9/4/2000;8/12/2025;Série A;Vasco da Gama;...
    j = imported[1]["Jemmes"]
    assert (j["status"], j["age"], j["nationality"], j["club"], j["competition"]) == (
        "Les", 25, "Brasil", "Vasco da Gama", "Série A")
    assert j["positions"]["raw"] == "D (C)"
    assert j["height_cm"] == 190
    assert (j["date_of_birth"], j["contract_expiry"], j["info.contract_start"]) == (
        "2000-04-09", "2030-12-31", "2025-12-08")
    assert j["stat.minutes"] == 29 and j["stat.average_rating"] == 6.90
    assert j["info.appearances_raw"] == "0 (1)" and j["attr.marking"] == 15
    assert j["stat.distance_km"] == 3.2
    assert j["info.coach_opinion_potential_stars"] == 5


def test_missing_is_not_zero(imported):
    # Line 4: ;Brenner;MO (C), PL (C);26;4,5;-1 €;...;Satisfeito;-;0;0;0;-;...
    b = imported[1]["Brenner"]
    assert b["status"] is None  # empty status cell
    assert b["stat.average_rating"] is None  # "-" is missing, not 0
    assert b["stat.minutes"] == 0  # a real zero
    assert b["info.valor_raw"] == "-1\u00a0€"  # kept as exported (no-break space), not read as money


def test_builtin_mappings_are_idempotent_and_match_the_fixtures(session):
    first = service.ensure_builtin_mappings(session)
    assert {m.name for m in first} == {"fm27-pt-plantel-equipa-principal", "fm27-pt-recrutamento-base-de-dados"}
    assert service.ensure_builtin_mappings(session) == []
    for d in service.builtin_definitions():
        stem = d["name"].replace("-", "_")
        assert d == json.loads((REAL / f"{stem}.mapping.json").read_text(encoding="utf-8"))
