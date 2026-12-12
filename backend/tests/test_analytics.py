import pytest

from save_assistant.analytics import confidence as C
from save_assistant.analytics.development import snapshot_delta
from save_assistant.analytics.metrics import (
    age_on,
    days_between,
    describe,
    per90,
    percentile_rank,
    ratio,
    reliability_band,
)
from save_assistant.analytics.profiles import role_profile_score


def test_per90():
    assert per90(3, 270).value == 1.0
    assert per90(1, 45).value == 2.0
    assert per90(None, 90).reason == "statistic missing"
    assert per90(2, None).reason == "minutes missing"
    assert per90(2, 0).value is None  # never divide-by-zero into 0


def test_ratio():
    assert ratio(1, 4).value == 0.25
    assert ratio(1, 0).value is None


def test_reliability():
    assert reliability_band(None, 10, 100)["band"] == "unknown"
    assert reliability_band(9, 10, 100)["band"] == "low"
    assert reliability_band(10, 10, 100)["band"] == "moderate"
    assert reliability_band(100, 10, 100)["band"] == "high"
    with pytest.raises(ValueError):
        reliability_band(5, 100, 10)


def test_percentile_midrank():
    pool = [1, 2, 3, 4]
    assert percentile_rank(1, pool, 2).value == 12.5
    assert percentile_rank(4, pool, 2).value == 87.5
    assert percentile_rank(2, [2, 2, 2, 2], 2).value == 50.0
    assert percentile_rank(3, [3, None], 2).value is None  # missing excluded -> pool too small
    assert percentile_rank(None, pool, 2).reason == "value missing"


def test_describe_and_dates():
    d = describe([3, None, 1, 2])
    assert d == {"n": 3, "missing": 1, "min": 1, "median": 2, "max": 3, "mean": 2.0}
    assert age_on("2000-06-15", "2030-06-14") == 29
    assert age_on("2000-06-15", "2030-06-15") == 30
    assert days_between("2030-01-01", "2030-01-31") == 30
    assert days_between("2030-01-01", None) is None


def test_role_profile_score():
    r = role_profile_score({"attr.a": 10, "attr.b": {"min": 8, "max": 12}}, {"attr.a": 1, "attr.b": 1, "attr.c": 2})
    assert r["score"] == 10.0
    assert r["attributes_missing"] == ["attr.c"]
    assert r["attributes_estimated_from_range"] == ["attr.b"]
    assert r["weight_coverage"] == 0.5
    with pytest.raises(ValueError):
        role_profile_score({}, {"attr.a": 0})


def test_snapshot_delta():
    d = snapshot_delta({"attr.a": 10, "attr.b": 5, "stat.x": 1}, {"attr.a": 12, "attr.b": 5, "attr.c": 3})
    assert d["changed"] == {"attr.a": {"from": 10.0, "to": 12.0, "change": 2.0}}
    assert d["newly_observed"] == ["attr.c"]


def test_confidence_weakest_factor():
    assert C.assess({"a": {"level": "high"}, "b": {"level": "low"}})["level"] == "low"
    assert C.assess({"a": {"level": "high"}, "b": {"level": "unknown"}})["level"] == "moderate"
    assert C.assess({"a": {"level": "unknown"}})["level"] == "low"
    assert C.assess({"a": {"level": "high"}})["level"] == "high"
    assert C.assess({})["level"] == "low"
    with pytest.raises(ValueError):
        C.assess({"a": {"level": "certain"}})
    assert C.completeness_factor(2, 4)["level"] == "moderate"
