"""Runs on real FM27 exports placed in tests/fixtures/real/ (skipped if none).

For each ``<name>.csv`` with a ``<name>.mapping.json`` next to it, the import
must account for every row and keep every raw value. Add
``<name>.expect.json`` (e.g. {"imported": 31}) to pin exact counts.
"""

import json
from datetime import date
from pathlib import Path

import pytest
from sqlalchemy import select

from save_assistant.ingestion import service
from save_assistant.persistence.models import PlayerSnapshot

REAL = Path(__file__).parent / "fixtures" / "real"
CASES = sorted(p for p in REAL.glob("*.csv") if p.with_suffix(".mapping.json").exists())


@pytest.mark.skipif(not CASES, reason="No real exports with mappings in tests/fixtures/real/")
@pytest.mark.parametrize("csv_path", CASES, ids=lambda p: p.stem)
def test_real_export(session, save, csv_path):
    mapping = service.create_mapping(session, json.loads(csv_path.with_suffix(".mapping.json").read_text()))
    content = csv_path.read_bytes()
    batch, _ = service.receive(session, save.id, filename=csv_path.name, content=content,
                               scope="own_squad", max_bytes=len(content) + 1)
    batch = service.apply(session, save.id, batch.id, mapping_id=mapping.id, game_date=date(2000, 1, 1))
    rep = batch.report
    assert rep["imported"] + rep["rejected"] + rep["queued_for_review"] == rep["rows_in_file"]
    for snap in session.scalars(select(PlayerSnapshot)):
        assert set(snap.raw) == set(batch.header)
    expect = csv_path.with_suffix(".expect.json")
    if expect.exists():
        for k, v in json.loads(expect.read_text()).items():
            assert rep[k] == v, k


def test_profile_any_real_csv():
    """Every real CSV (with or without mapping) must at least be readable and profiled."""
    from save_assistant.ingestion import files
    from save_assistant.ingestion.profile import profile_table

    for p in sorted(REAL.glob("*.csv")):
        t = files.read_table(files.decode(p.read_bytes()).text)
        prof = profile_table(t.header, t.rows)
        assert prof["column_count"] == len(t.header)
