import pytest

from save_assistant.ingestion.mapping import ColumnSpec, MappingDefinition
from save_assistant.ingestion.positions import PositionParseError, groups_of, parse_fm_positions
from save_assistant.ingestion.values import ValueError_, convert
from tests.tokens import UID_MAPPING

M = MappingDefinition.model_validate(UID_MAPPING)


def spec(header):
    return next(c for c in M.columns if c.header == header)


def test_missing_tokens_stay_none_never_zero():
    assert convert("-", spec("h_c"), M) is None
    assert convert("", spec("h_c"), M) is None
    assert convert("0", spec("h_c"), M) == 0


def test_int_and_float():
    assert convert("12", spec("h_c"), M) == 12
    with pytest.raises(ValueError_):
        convert("1.5", spec("h_c"), M)
    assert convert("0.25", spec("h_r"), M) == 0.25


def test_money_suffix_and_symbols():
    assert convert("1.5k", spec("h_w"), M) == 1500
    assert convert("$2k", spec("h_w"), M) == 2000


def test_decimal_comma_mapping():
    m = MappingDefinition.model_validate({**UID_MAPPING, "decimal_separator": ",", "thousands_separator": "."})
    s = ColumnSpec(header="x", field="stat.x", type="float", stat_kind="rate")
    assert convert("1.234,5", s, m) == 1234.5


def test_range_and_date():
    assert convert("8-12", spec("h_a"), M) == {"min": 8, "max": 12}
    assert convert("9", spec("h_a"), M) == {"min": 9, "max": 9}
    with pytest.raises(ValueError_):
        convert("12-8", spec("h_a"), M)
    assert convert("2027-06-30", spec("h_end"), M) == "2027-06-30"
    with pytest.raises(ValueError_):
        convert("30/06/2027", spec("h_end"), M)


def test_position_notation():
    parsed = parse_fm_positions("D (RC), DM, AM/ST (C)".replace("AM/ST (C)", "AM (C), ST"))
    assert [(p["position"], p["side"], p["group"]) for p in parsed] == [
        ("D", "R", "FB"), ("D", "C", "CB"), ("DM", "", "DM"), ("AM", "C", "AM"), ("ST", "", "ST")]
    assert groups_of({"parsed": parsed}) == ["FB", "CB", "DM", "AM", "ST"]
    assert [p["group"] for p in parse_fm_positions("D/WB (L)")] == ["FB", "WB"]


@pytest.mark.parametrize("bad", ["X", "D", "GK (C)", "M (Q)"])
def test_position_errors(bad):
    with pytest.raises(PositionParseError):
        parse_fm_positions(bad)


def test_mapping_rules():
    with pytest.raises(ValueError):
        MappingDefinition.model_validate({**UID_MAPPING, "identity": {"strategy": "composite", "fields": ["name"]}})
    bad_cols = [{"header": "h", "field": "nonsense", "type": "text"}]
    with pytest.raises(ValueError):
        MappingDefinition.model_validate({**UID_MAPPING, "columns": bad_cols})
    with pytest.raises(ValueError):
        ColumnSpec(header="h", field="stat.x", type="int")  # stat without kind
    with pytest.raises(ValueError):
        ColumnSpec(header="h", field="contract_expiry", type="date")  # date without formats
