"""Mechanics added for the first real export: positional mappings, money
ranges with case-sensitive suffixes, the Portuguese position notation and
range-aware comparisons. Inputs are abstract tokens (tests/README.md)."""

import pytest
from pydantic import ValidationError

from save_assistant.analytics.bounds import against_max, bounds, is_range
from save_assistant.ingestion.mapping import ColumnSpec, MappingDefinition
from save_assistant.ingestion.positions import PositionParseError, parse_fm_positions_pt
from save_assistant.ingestion.values import ValueError_, convert
from tests.tokens import import_table

POSITIONAL = {
    "name": "token-positional",
    "header_mode": "by_position",
    "file_header": ["h_b", "h_a", "h_c"],
    "columns": [
        {"position": 0, "header": "label", "field": "name", "type": "text"},
        {"position": 1, "header": "group", "field": "nationality", "type": "text"},
        {"position": 2, "header": "amount", "field": "market_value", "type": "money_range",
         "strip_tokens": ["¤", "/w"], "suffix_multipliers": {"M": 1000000, "m": 1000}},
    ],
    "identity": {"strategy": "composite", "fields": ["name", "nationality"]},
    "decimal_separator": ",",
}


def _money():
    return ColumnSpec(header="x", field="market_value", type="money_range", strip_tokens=["¤", "/w"],
                      suffix_multipliers={"M": 1000000, "m": 1000})


def test_money_range_suffixes_are_case_sensitive():
    m = MappingDefinition.model_validate(POSITIONAL)
    assert convert("950m ¤ - 10M ¤", _money(), m) == {"min": 950000.0, "max": 10000000.0}
    assert convert("9,75m ¤ - 11m ¤ /w", _money(), m) == {"min": 9750.0, "max": 11000.0}
    assert convert("2,6M ¤", _money(), m) == {"min": 2600000.0, "max": 2600000.0}
    assert convert("0 ¤", _money(), m) == {"min": 0.0, "max": 0.0}  # a real zero stays zero


def test_undeclared_suffix_is_an_error_not_a_silent_magnitude_change():
    m = MappingDefinition.model_validate(POSITIONAL)
    with pytest.raises(ValueError_) as exc:
        convert("5K ¤", _money(), m)
    assert exc.value.code == "unknown_suffix"
    with pytest.raises(ValueError_):
        convert("3M ¤ - 1M ¤", _money(), m)


def test_positional_mapping_validation():
    with pytest.raises(ValidationError):
        MappingDefinition.model_validate({**POSITIONAL, "file_header": None})
    bad = {**POSITIONAL, "columns": [dict(POSITIONAL["columns"][0], position=None), *POSITIONAL["columns"][1:]]}
    with pytest.raises(ValidationError):
        MappingDefinition.model_validate(bad)
    with pytest.raises(ValidationError):  # position used outside by_position
        MappingDefinition.model_validate({**POSITIONAL, "header_mode": "by_name"})
    m = MappingDefinition.model_validate(POSITIONAL)
    assert m.matches(["h_b", "h_a", "h_c"]) and not m.matches(["h_a", "h_b", "h_c"])
    assert m.raw_keys(["h_b", "h_a", "h_c"]) == ["[0] h_b", "[1] h_a", "[2] h_c"]


def test_positional_import_reads_by_position_and_keeps_raw(session, save):
    from save_assistant.ingestion import service

    mapping = service.create_mapping(session, POSITIONAL)
    content = "h_b;h_a;h_c\r\ntok-1;g1;1m ¤ - 2m ¤\r\ntok-2;g2;N\r\n".encode()
    batch, _ = import_table(session, save.id, content, scope="scouting", mapping_id=mapping.id)
    rep = batch.report
    assert rep["imported"] == 2 and rep["unmapped_headers"] == []
    from sqlalchemy import select

    from save_assistant.persistence.models import ImportIssue, PlayerSnapshot
    snaps = {s.data["name"]: s for s in session.scalars(select(PlayerSnapshot))}
    assert snaps["tok-1"].data["market_value"] == {"min": 1000.0, "max": 2000.0}
    assert snaps["tok-1"].raw == {"[0] h_b": "tok-1", "[1] h_a": "g1", "[2] h_c": "1m ¤ - 2m ¤"}
    # A bad value is kept as missing with a warning, never dropped or zeroed.
    assert snaps["tok-2"].data["market_value"] is None
    issue = session.scalars(select(ImportIssue)).one()
    assert issue.column == "amount" and issue.severity == "warning"


def test_portuguese_position_notation():
    p = parse_fm_positions_pt("D/DA (D), MD, MO (EC), PL (C), GR")
    assert [(x["label"], x["group"]) for x in p] == [
        ("D (D)", "FB"), ("DA (D)", "WB"), ("MD", "DM"), ("MO (E)", "W"), ("MO (C)", "AM"),
        ("PL (C)", "ST"), ("GR", "GK")]
    for bad in ("MD (C)", "DA (C)", "XX (C)", "M"):
        with pytest.raises(PositionParseError):
            parse_fm_positions_pt(bad)


def test_bounds_and_limits():
    assert bounds(None) is None and bounds(3) == (3.0, 3.0) and bounds({"min": 1, "max": 2}) == (1.0, 2.0)
    assert is_range({"min": 1, "max": 2}) and not is_range({"min": 2, "max": 2})
    assert against_max({"min": 1, "max": 2}, 2) == "within"
    assert against_max({"min": 1, "max": 3}, 2) == "crosses"
    assert against_max({"min": 3, "max": 4}, 2) == "above"
    assert against_max(None, 2) == "unknown"
