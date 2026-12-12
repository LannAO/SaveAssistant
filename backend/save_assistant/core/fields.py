"""Canonical field vocabulary.

Core fields have fixed meaning. Attributes and statistics use open namespaces
(``attr.<name>``, ``stat.<name>``) whose names are chosen when a mapping is
written from a real export; nothing here lists FM27 columns.
"""

from __future__ import annotations

import re

CORE_FIELDS: dict[str, str] = {
    # identity
    "name": "Player name as shown in the export",
    "source_uid": "A stable game identifier for the player, if the export has one",
    "date_of_birth": "Date of birth",
    "age": "Age in years as exported",
    "nationality": "Nationality",
    # context
    "club": "Club the player belongs to",
    "competition": "Competition / division the statistics were produced in",
    "positions": "Positions as exported (parsed by the mapping's position parser)",
    # contract & economics
    "wage": "Wage amount, in the unit declared by the mapping",
    "contract_expiry": "Contract expiry date",
    "market_value": "Market/transfer value",
    "asking_price": "Asking price",
    # availability
    "height_cm": "Height in centimetres",
    "weight_kg": "Weight in kilograms",
    "preferred_foot": "Preferred foot",
    "status": "Availability/status text",
}

NAMESPACE_RE = re.compile(r"^(attr|stat|info)\.[a-z0-9_]+$")

# How a statistic aggregates. Only "count" statistics are converted to per-90.
STAT_KINDS = {
    "minutes": "Minutes played (the per-90 denominator)",
    "appearances": "Appearances / starts",
    "count": "A count accumulated over minutes (goals, tackles...) — per-90 eligible",
    "rate": "Already a rate or ratio (per-90 values, %, averages) — never re-normalised",
    "rating": "An average match rating",
}


def is_valid_field(field: str) -> bool:
    return field in CORE_FIELDS or bool(NAMESPACE_RE.match(field))


def namespace(field: str) -> str:
    return field.split(".", 1)[0] if "." in field else "core"
