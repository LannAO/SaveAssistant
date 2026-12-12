"""Generic value converters driven by a mapping. Missing stays missing (None)."""

from __future__ import annotations

import re
from datetime import date, datetime

from save_assistant.ingestion.mapping import ColumnSpec, MappingDefinition
from save_assistant.ingestion.positions import PositionParseError, parse_fm_positions


class ValueError_(Exception):
    """A cell could not be converted. Carries a stable code."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


_NUM_CHARS = re.compile(r"[^0-9+\-.,]")


def _normalize_number(text: str, m: MappingDefinition) -> str:
    t = text.strip().replace(" ", " ")
    if m.thousands_separator:
        t = t.replace(m.thousands_separator, "")
    if m.decimal_separator == ",":
        t = t.replace(",", ".")
    return t.replace(" ", "")


def _split_suffix(text: str, spec: ColumnSpec) -> tuple[str, float]:
    for suffix, mult in sorted(spec.suffix_multipliers.items(), key=lambda kv: -len(kv[0])):
        if text.endswith(suffix):
            return text[: -len(suffix)], mult
    return text, 1.0


def to_number(text: str, spec: ColumnSpec, m: MappingDefinition, *, integer: bool):
    t = _normalize_number(text, m)
    t, mult = _split_suffix(t, spec)
    t = _NUM_CHARS.sub("", t) if spec.type == "money" else t
    try:
        value = float(t) * mult
    except ValueError as exc:
        raise ValueError_("not_a_number", f"'{text}' is not a number") from exc
    if integer:
        if value != int(value):
            raise ValueError_("not_an_integer", f"'{text}' is not an integer")
        return int(value)
    return value


def convert(text: str, spec: ColumnSpec, m: MappingDefinition):
    """Return the canonical value, or None for a declared missing token."""
    if text.strip() in m.missing_tokens:
        return None
    raw = text.strip()
    match spec.type:
        case "text":
            return raw
        case "int":
            return to_number(raw, spec, m, integer=True)
        case "float" | "money":
            return to_number(raw, spec, m, integer=False)
        case "percent":
            return to_number(raw.rstrip("%").strip(), spec, m, integer=False)
        case "date":
            for fmt in spec.date_formats:
                try:
                    return datetime.strptime(raw, fmt).date().isoformat()
                except ValueError:
                    continue
            raise ValueError_("bad_date", f"'{text}' does not match {spec.date_formats}")
        case "int_range":
            parts = [p.strip() for p in raw.split("-")]
            if len(parts) == 1:
                v = to_number(parts[0], spec, m, integer=True)
                return {"min": v, "max": v}
            if len(parts) == 2:
                lo = to_number(parts[0], spec, m, integer=True)
                hi = to_number(parts[1], spec, m, integer=True)
                if lo > hi:
                    raise ValueError_("bad_range", f"'{text}': lower bound above upper bound")
                return {"min": lo, "max": hi}
            raise ValueError_("bad_range", f"'{text}' is not a range")
        case "bool":
            if raw in spec.true_tokens:
                return True
            if raw in spec.false_tokens:
                return False
            raise ValueError_("bad_bool", f"'{text}' is not a declared true/false token")
        case "position_list":
            if m.position_parser == "fm_notation":
                try:
                    parsed = parse_fm_positions(raw)
                except PositionParseError as exc:
                    raise ValueError_("bad_position", str(exc)) from exc
                return {"raw": raw, "parsed": parsed}
            return {"raw": raw, "parsed": None}
    raise ValueError_("unknown_type", f"Unknown type {spec.type}")  # pragma: no cover


def iso_to_date(value: str | None) -> date | None:
    return date.fromisoformat(value) if value else None
