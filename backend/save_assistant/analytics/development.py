"""Change between two observed snapshots. Only observed values are compared."""

from __future__ import annotations

from save_assistant.analytics.profiles import attribute_value


def snapshot_delta(older: dict, newer: dict, prefix: str = "attr.") -> dict:
    changes, appeared, disappeared = {}, [], []
    keys = sorted({k for k in (*older, *newer) if k.startswith(prefix)})
    for k in keys:
        a, _ = attribute_value(older.get(k))
        b, _ = attribute_value(newer.get(k))
        if a is None and b is None:
            continue
        if a is None:
            appeared.append(k)
        elif b is None:
            disappeared.append(k)
        elif a != b:
            changes[k] = {"from": a, "to": b, "change": round(b - a, 2)}
    return {"changed": changes, "newly_observed": appeared, "no_longer_observed": disappeared}
