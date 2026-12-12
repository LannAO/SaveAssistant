"""User-defined role profiles: weighted mean of chosen attributes.

There is no built-in knowledge of which attributes a role needs; the user
defines it. Range-valued attributes (scouting uncertainty, e.g. min/max) use
their midpoint and the result reports that uncertainty explicitly.
"""

from __future__ import annotations

from save_assistant.core.i18n import tr


def attribute_value(v) -> tuple[float | None, bool]:
    """Return (value, is_estimate)."""
    if v is None:
        return None, False
    if isinstance(v, dict) and "min" in v and "max" in v:
        return (v["min"] + v["max"]) / 2.0, v["min"] != v["max"]
    if isinstance(v, (int, float)):
        return float(v), False
    return None, False


def role_profile_score(data: dict, weights: dict[str, float]) -> dict:
    if not weights:
        raise ValueError("A role profile needs at least one attribute")
    if any(w <= 0 for w in weights.values()):
        raise ValueError("Weights must be positive")
    used, missing, estimated = {}, [], []
    total_w = 0.0
    acc = 0.0
    for attr, w in weights.items():
        val, est = attribute_value(data.get(attr))
        if val is None:
            missing.append(attr)
            continue
        used[attr] = val
        if est:
            estimated.append(attr)
        acc += val * w
        total_w += w
    coverage = round(total_w / sum(weights.values()), 3)
    return {
        "score": round(acc / total_w, 2) if total_w else None,
        "attributes_used": used,
        "attributes_missing": missing,
        "attributes_estimated_from_range": estimated,
        "weight_coverage": coverage,
        "note": tr("Weighted mean on the export's attribute scale; not a performance prediction."),
    }
