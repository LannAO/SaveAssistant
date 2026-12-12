"""Rule-based confidence in the *evidence* behind an assessment (brief §11).

Not a probability of success. Each factor is rated high/moderate/low/unknown;
the overall level is the weakest rated factor (unknown counts as moderate
unless every factor is unknown, which gives low). Reasons are always returned.
"""

from __future__ import annotations

from save_assistant.core.i18n import tr

LEVELS = ["low", "moderate", "high"]


def assess(factors: dict[str, dict]) -> dict:
    """factors: name -> {"level": high|moderate|low|unknown, "reason": str}"""
    if not factors:
        return {"level": "low", "reasons": [tr("No evidence factors were provided.")]}
    rated = []
    reasons = []
    for name, f in factors.items():
        level = f.get("level", "unknown")
        if level not in (*LEVELS, "unknown"):
            raise ValueError(f"invalid level {level} for factor {name}")
        reasons.append(f"{tr(name)}: {tr(level)} — {f.get('reason', '')}".rstrip(" —"))
        rated.append(level)
    known = [lv for lv in rated if lv != "unknown"]
    if not known:
        overall = "low"
    else:
        floor = min(known, key=LEVELS.index)
        if "unknown" in rated and floor == "high":
            floor = "moderate"
        overall = floor
    return {"level": overall, "reasons": reasons, "method": "weakest-factor rule"}


def completeness_factor(present: int, expected: int) -> dict:
    if expected == 0:
        return {"level": "unknown", "reason": tr("no fields expected")}
    share = present / expected
    level = "high" if share == 1 else "moderate" if share >= 0.5 else "low"
    return {"level": level, "reason": tr("{present}/{expected} required fields present", present=present, expected=expected)}


def reliability_factor(band: str) -> dict:
    mapping = {"high": "high", "moderate": "moderate", "low": "low", "unknown": "unknown"}
    return {"level": mapping[band], "reason": tr("minutes sample is {band}", band=tr(band))}


def staleness_factor(days_old: int | None) -> dict:
    if days_old is None:
        return {"level": "unknown", "reason": tr("date of the data is unknown")}
    level = "high" if days_old <= 30 else "moderate" if days_old <= 120 else "low"
    return {"level": level, "reason": tr("latest data is {days} in-game days old", days=days_old)}
