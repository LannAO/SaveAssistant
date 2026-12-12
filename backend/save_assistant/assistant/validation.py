"""Response validation: flag numbers in the answer that no tool returned.

This is a guard, not a proof: it cannot tell whether a number is used
correctly, only whether it appeared in any tool output of the turn (or the
user's own message). Unverified numbers are stored with the message.
"""

from __future__ import annotations

import json
import re

_NUM = re.compile(r"(?<![\w.])[-+]?\d+(?:[.,]\d+)?")


def _numbers(text: str) -> set[float]:
    out = set()
    for m in _NUM.findall(text):
        try:
            out.add(round(float(m.replace(",", ".")), 2))
        except ValueError:
            continue
    return out


def _collect(obj, acc: set[float]) -> None:
    if isinstance(obj, bool) or obj is None:
        return
    if isinstance(obj, (int, float)):
        acc.add(round(float(obj), 2))
        acc.add(round(float(obj), 1))
        acc.add(float(round(obj)))
    elif isinstance(obj, str):
        acc |= _numbers(obj)
    elif isinstance(obj, dict):
        for v in obj.values():
            _collect(v, acc)
    elif isinstance(obj, list):
        for v in obj:
            _collect(v, acc)


def unverified_numbers(answer: str, tool_outputs: list, user_text: str = "") -> list[float]:
    known: set[float] = set()
    for out in tool_outputs:
        _collect(json.loads(json.dumps(out, default=str)), known)
    known |= _numbers(user_text)
    # Small integers are usually counts/list markers in prose; years are dates.
    return sorted(n for n in _numbers(answer) if n not in known and not (0 <= n <= 10 and n == int(n)))
