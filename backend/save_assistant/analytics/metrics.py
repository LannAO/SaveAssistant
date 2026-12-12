"""Core deterministic metrics. See docs/methodology/metrics.md.

Conventions:
- ``None`` means "not available / not computable". It is never turned into 0.
- Functions return the value *and* why it is missing when it is missing.
"""

from __future__ import annotations

from dataclasses import dataclass
from statistics import median

from save_assistant.core.i18n import tr


@dataclass(frozen=True)
class Computed:
    value: float | None
    reason: str | None = None  # set when value is None

    def as_dict(self) -> dict:
        return {"value": self.value, "reason": self.reason}


def per90(count: float | None, minutes: float | None) -> Computed:
    """count / minutes * 90. Only for statistics declared stat_kind='count'."""
    if count is None:
        return Computed(None, "statistic missing")
    if minutes is None:
        return Computed(None, "minutes missing")
    if minutes <= 0:
        return Computed(None, "no minutes played")
    return Computed(round(count / minutes * 90.0, 4))


def ratio(numerator: float | None, denominator: float | None) -> Computed:
    if numerator is None or denominator is None:
        return Computed(None, "input missing")
    if denominator == 0:
        return Computed(None, "denominator is zero")
    return Computed(round(numerator / denominator, 4))


def reliability_band(minutes: float | None, low_below: int, high_from: int) -> dict:
    """Describe sample size. Thresholds are configurable operating defaults."""
    if low_below >= high_from:
        raise ValueError("low_below must be lower than high_from")
    if minutes is None:
        band = "unknown"
    elif minutes < low_below:
        band = "low"
    elif minutes < high_from:
        band = "moderate"
    else:
        band = "high"
    return {
        "band": band,
        "minutes": minutes,
        "thresholds": {"low_below": low_below, "high_from": high_from},
    }


def percentile_rank(value: float | None, pool: list[float | None], min_pool: int) -> Computed:
    """Mid-rank percentile of ``value`` within ``pool`` (missing values excluded).

    pct = 100 * (count_below + 0.5 * count_equal) / n
    The pool should already contain ``value`` itself if the player is a member.
    """
    if value is None:
        return Computed(None, tr("value missing"))
    clean = [v for v in pool if v is not None]
    if len(clean) < min_pool:
        return Computed(None, tr("comparison pool too small ({n} < {min})", n=len(clean), min=min_pool))
    below = sum(1 for v in clean if v < value)
    equal = sum(1 for v in clean if v == value)
    return Computed(round(100.0 * (below + 0.5 * equal) / len(clean), 1))


def describe(pool: list[float | None]) -> dict:
    clean = sorted(v for v in pool if v is not None)
    if not clean:
        return {"n": 0, "missing": len(pool)}
    return {
        "n": len(clean),
        "missing": len(pool) - len(clean),
        "min": clean[0],
        "median": median(clean),
        "max": clean[-1],
        "mean": round(sum(clean) / len(clean), 4),
    }


def age_on(date_of_birth_iso: str | None, on_iso: str) -> int | None:
    if not date_of_birth_iso:
        return None
    from datetime import date

    dob, on = date.fromisoformat(date_of_birth_iso), date.fromisoformat(on_iso)
    return on.year - dob.year - ((on.month, on.day) < (dob.month, dob.day))


def days_between(start_iso: str, end_iso: str | None) -> int | None:
    if not end_iso:
        return None
    from datetime import date

    return (date.fromisoformat(end_iso) - date.fromisoformat(start_iso)).days
