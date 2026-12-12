"""Checks specific values of the real FM27 (Portuguese) recruitment export
against the file itself. Skipped if the fixture is absent.

Every expected value below is copied from the real file, row by row; nothing
here is invented.
"""

import json
from datetime import date
from pathlib import Path

import pytest
from sqlalchemy import select

from save_assistant.ingestion import service
from save_assistant.persistence.models import PlayerSnapshot

BASE = Path(__file__).parent / "fixtures" / "real" / "fm27_pt_recrutamento_base_de_dados"
pytestmark = pytest.mark.skipif(not BASE.with_suffix(".csv").exists(), reason="real fixture absent")


@pytest.fixture
def snaps(session, save):
    mapping = service.create_mapping(session, json.loads(BASE.with_suffix(".mapping.json").read_text()))
    content = BASE.with_suffix(".csv").read_bytes()
    batch, _ = service.receive(session, save.id, filename="real.csv", content=content, scope="scouting",
                               max_bytes=len(content) + 1)
    # The mapping is found automatically from the exact header line.
    assert [c["id"] for c in batch.report["candidate_mappings"]] == [mapping.id]
    service.apply(session, save.id, batch.id, game_date=date(2000, 1, 1))
    return {s.data["name"]: s.data for s in session.scalars(select(PlayerSnapshot))}


def test_row_values(snaps):
    # File line 2: ;Pedro Lima;BRA;São Paulo;D/DA (D);19;5;4,5;;22M € - 26M €;9,75m € - 11m € p/s;17;Completa
    p = snaps["Pedro Lima"]
    assert (p["nationality"], p["club"], p["age"], p["status"]) == ("BRA", "São Paulo", 19, None)
    assert [x["group"] for x in p["positions"]["parsed"]] == ["FB", "WB"]
    assert p["market_value"] == {"min": 22_000_000, "max": 26_000_000}
    assert p["wage"] == {"min": 9_750, "max": 11_000}
    assert p["info.recomendacao"] == 17 and p["info.scout_knowledge"] == "Completa"
    assert p["info.eficacia"] is None


def test_missing_markers_and_real_zeros(snaps):
    # Line 166: JL;Nathan;BRA;-;M (C), MO (DEC);29;4,5;4,5;;0 €;N/D;15;Completa
    n = snaps["Nathan"]
    assert n["club"] is None and n["wage"] is None  # "-" and "N/D" are missing, not zero
    assert n["market_value"] == {"min": 0, "max": 0}  # "0 €" is a real zero
    assert n["status"] == "JL"
    # Line 92: ...;85 € - 140 € p/s;-;Conhecimento mínimo
    assert snaps["Lucas Acosta"]["info.recomendacao"] is None


def test_lowercase_m_is_thousands_uppercase_is_millions(snaps):
    # Line 33: ;Guga;...;950m € - 10M €;8,75m € - 10m € p/s;16;Completa
    assert snaps["Guga"]["market_value"] == {"min": 950_000, "max": 10_000_000}
    # Line 153: ...;4,5m € - 45m €;2 € p/s;...
    g = snaps["Gonzalo López Assali"]
    assert g["market_value"] == {"min": 4_500, "max": 45_000} and g["wage"] == {"min": 2, "max": 2}


def test_every_row_has_parsed_positions(snaps):
    assert len(snaps) == 171
    assert all(s["positions"]["parsed"] for s in snaps.values())
