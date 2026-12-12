"""Parsers for Football Manager's position notation, e.g. ``D (RC), DM``.

``fm_notation`` (English): the long-standing FM convention, NOT yet verified
against a real FM27 export.

``fm_notation_pt`` (Portuguese): built from the codes observed in a real FM27
export in Portuguese (recruitment view, 2026-12-12): GR, D, DA, MD, M, MO, PL
with sides D (direita), E (esquerda), C (centro), e.g. ``D/DA (D)``,
``MD, M (C)``, ``MO (DEC), PL (C)``. The code meanings follow FM's Portuguese
localisation and are documented in docs/data/schemas/; confirm in game if a
grouping looks wrong. Codes are translated to the English internal codes so
comparison groups are shared.

Mappings must opt in; anything that does not parse is reported, never guessed.
"""

from __future__ import annotations

import re

from save_assistant.core.i18n import tr

# Base position codes and the sides each one can take.
_BASES = {
    "GK": "",
    "D": "RLC",
    "WB": "RL",
    "DM": "",
    "M": "RLC",
    "AM": "RLC",
    "ST": "",
    "S": "",
}
_TOKEN = re.compile(r"^\s*([A-Z/]+)\s*(?:\(([A-Z]+)\))?\s*$")

# Position groups used for comparison pools. A player belongs to every group
# their listed positions cover; no "primary" position is inferred.
GROUPS = {
    ("GK", ""): "GK",
    ("D", "C"): "CB",
    ("D", "R"): "FB",
    ("D", "L"): "FB",
    ("WB", "R"): "WB",
    ("WB", "L"): "WB",
    ("DM", ""): "DM",
    ("M", "C"): "CM",
    ("M", "R"): "WM",
    ("M", "L"): "WM",
    ("AM", "C"): "AM",
    ("AM", "R"): "W",
    ("AM", "L"): "W",
    ("ST", ""): "ST",
    ("S", ""): "ST",
}


class PositionParseError(Exception):
    pass


def _split_top_level(text: str) -> list[str]:
    parts, depth, cur = [], 0, ""
    for ch in text:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == "," and depth == 0:
            parts.append(cur)
            cur = ""
        else:
            cur += ch
    parts.append(cur)
    return [p for p in (p.strip() for p in parts) if p]


def parse_fm_positions(text: str) -> list[dict]:
    """Return [{"position": "D", "side": "R", "group": "FB"}, ...]."""
    out: list[dict] = []
    for token in _split_top_level(text):
        m = _TOKEN.match(token)
        if not m:
            raise PositionParseError(tr("Unrecognised position token '{token}'", token=token))
        bases, sides = m.group(1).split("/"), m.group(2) or ""
        for base in bases:
            if base not in _BASES:
                raise PositionParseError(tr("Unknown position code '{code}' in '{token}'", code=base, token=token))
            allowed = _BASES[base]
            if not allowed:
                if sides:
                    raise PositionParseError(tr("'{code}' does not take a side in '{token}'", code=base, token=token))
                out.append({"position": base, "side": "", "group": GROUPS[(base, "")]})
                continue
            if not sides:
                raise PositionParseError(tr("'{code}' needs a side in '{token}'", code=base, token=token))
            for side in sides:
                if side not in allowed:
                    raise PositionParseError(tr("Side '{side}' invalid for '{code}' in '{token}'", side=side, code=base, token=token))
                out.append({"position": base, "side": side, "group": GROUPS[(base, side)]})
    return out


def groups_of(positions_value: dict | None) -> list[str]:
    if not positions_value or not positions_value.get("parsed"):
        return []
    seen: list[str] = []
    for p in positions_value["parsed"]:
        if p["group"] not in seen:
            seen.append(p["group"])
    return seen


# Portuguese code -> (internal code, sides it takes in the observed export).
_PT_BASES = {
    "GR": ("GK", ""),
    "D": ("D", "DEC"),
    "DA": ("WB", "DE"),
    "MD": ("DM", ""),
    "M": ("M", "DEC"),
    "MO": ("AM", "DEC"),
    "PL": ("ST", "C"),
}
_PT_SIDES = {"D": "R", "E": "L", "C": "C"}


def parse_fm_positions_pt(text: str) -> list[dict]:
    """Like parse_fm_positions for the Portuguese notation. Each entry keeps
    the exported code as ``label``; ``position``/``side`` are internal codes."""
    out: list[dict] = []
    for token in _split_top_level(text):
        m = _TOKEN.match(token)
        if not m:
            raise PositionParseError(tr("Unrecognised position token '{token}'", token=token))
        bases, sides = m.group(1).split("/"), m.group(2) or ""
        for base in bases:
            if base not in _PT_BASES:
                raise PositionParseError(tr("Unknown position code '{code}' in '{token}'", code=base, token=token))
            internal, allowed = _PT_BASES[base]
            if not allowed:
                if sides:
                    raise PositionParseError(tr("'{code}' does not take a side in '{token}'", code=base, token=token))
                out.append({"label": base, "position": internal, "side": "", "group": GROUPS[(internal, "")]})
                continue
            if not sides:
                raise PositionParseError(tr("'{code}' needs a side in '{token}'", code=base, token=token))
            for side in sides:
                if side not in allowed:
                    raise PositionParseError(tr("Side '{side}' invalid for '{code}' in '{token}'", side=side, code=base, token=token))
                internal_side = _PT_SIDES[side]
                # The striker code carries a "(C)" side in this notation; the
                # internal striker group has no side.
                key = (internal, "") if internal == "ST" else (internal, internal_side)
                out.append({"label": f"{base} ({side})", "position": internal,
                            "side": key[1], "group": GROUPS[key]})
    return out
