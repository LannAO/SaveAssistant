"""Numbers that may arrive as an exact value or as a {"min", "max"} range.

Some exports show estimates as ranges (e.g. wage and value in a scouting view).
A range is never collapsed to a midpoint: comparisons say whether the whole
range, part of it, or none of it satisfies a limit.
"""

from __future__ import annotations


def bounds(value) -> tuple[float, float] | None:
    if value is None:
        return None
    if isinstance(value, dict):
        lo, hi = value.get("min"), value.get("max")
        if lo is None or hi is None:
            return None
        return float(lo), float(hi)
    return float(value), float(value)


def is_range(value) -> bool:
    b = bounds(value)
    return b is not None and b[0] != b[1]


def against_max(value, limit: float) -> str:
    """'within' (all of it <= limit), 'crosses' (part of the range), 'above', or 'unknown'."""
    b = bounds(value)
    if b is None:
        return "unknown"
    lo, hi = b
    if hi <= limit:
        return "within"
    if lo <= limit:
        return "crosses"
    return "above"
