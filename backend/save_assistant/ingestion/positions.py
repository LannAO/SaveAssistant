"""Parser for Football Manager's position notation, e.g. ``D (RC), DM``.

STATUS: the notation (role letters followed by side letters in brackets) is
the long-standing FM convention, but it has NOT yet been verified against a
real FM27 export. Mappings must opt in with ``position_parser: fm_notation``;
anything that does not parse is reported, never guessed.
"""

from __future__ import annotations

import re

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
            raise PositionParseError(f"Unrecognised position token '{token}'")
        bases, sides = m.group(1).split("/"), m.group(2) or ""
        for base in bases:
            if base not in _BASES:
                raise PositionParseError(f"Unknown position code '{base}' in '{token}'")
            allowed = _BASES[base]
            if not allowed:
                if sides:
                    raise PositionParseError(f"'{base}' does not take a side in '{token}'")
                out.append({"position": base, "side": "", "group": GROUPS[(base, "")]})
                continue
            if not sides:
                raise PositionParseError(f"'{base}' needs a side in '{token}'")
            for side in sides:
                if side not in allowed:
                    raise PositionParseError(f"Side '{side}' invalid for '{base}' in '{token}'")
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
