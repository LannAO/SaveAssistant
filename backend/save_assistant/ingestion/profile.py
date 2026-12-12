"""Column profiling of a real export, used to document schemas (Stage B)."""

from __future__ import annotations

import re
from collections import Counter

_INT = re.compile(r"^[+-]?\d+$")
_DEC = re.compile(r"^[+-]?\d+[.,]\d+$")
_RANGE = re.compile(r"^\d+\s*-\s*\d+$")
_PCT = re.compile(r"^[+-]?\d+([.,]\d+)?\s*%$")


def classify(value: str) -> str:
    v = value.strip()
    if v == "":
        return "empty"
    if _INT.match(v):
        return "integer"
    if _DEC.match(v):
        return "decimal"
    if _PCT.match(v):
        return "percent"
    if _RANGE.match(v):
        return "range"
    if len(v) <= 2 and not v.isalnum():
        return "symbol"
    return "text"


def profile_table(header: list[str], rows: list[list[str]], sample_size: int = 5) -> dict:
    columns = []
    for idx, name in enumerate(header):
        values = [r[idx] if idx < len(r) else "" for r in rows]
        kinds = Counter(classify(v) for v in values)
        distinct: list[str] = []
        for v in values:
            if v.strip() and v not in distinct:
                distinct.append(v)
            if len(distinct) >= sample_size:
                break
        symbols = sorted({v.strip() for v in values if classify(v) == "symbol"})
        columns.append(
            {
                "index": idx,
                "header": name,
                "non_empty": sum(1 for v in values if v.strip()),
                "kinds": dict(kinds),
                "symbols_seen": symbols,
                "sample_values": distinct,
            }
        )
    return {"row_count": len(rows), "column_count": len(header), "columns": columns}
