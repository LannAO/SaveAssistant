"""Abstract token tables for mechanics tests (see tests/README.md)."""

from __future__ import annotations

from datetime import date

from save_assistant.ingestion import service

UID_MAPPING = {
    "name": "token-uid",
    "description": "Abstract test mapping (not an FM format)",
    "columns": [
        {"header": "h_id", "field": "source_uid", "type": "text"},
        {"header": "h_label", "field": "name", "type": "text"},
        {"header": "h_pos", "field": "positions", "type": "position_list"},
        {"header": "h_m", "field": "stat.m", "type": "int", "stat_kind": "minutes"},
        {"header": "h_c", "field": "stat.c", "type": "int", "stat_kind": "count"},
        {"header": "h_r", "field": "stat.r", "type": "float", "stat_kind": "rate"},
        {"header": "h_a", "field": "attr.a", "type": "int_range"},
        {"header": "h_w", "field": "wage", "type": "money", "suffix_multipliers": {"k": 1000}},
        {"header": "h_end", "field": "contract_expiry", "type": "date", "date_formats": ["%Y-%m-%d"]},
        {"header": "h_comp", "field": "competition", "type": "text"},
        {"header": "h_age", "field": "age", "type": "int"},
    ],
    "identity": {"strategy": "source_uid", "fields": ["source_uid"]},
    "missing_tokens": ["", "-"],
    "position_parser": "fm_notation",
}

COMPOSITE_MAPPING = {
    "name": "token-composite",
    "columns": [
        {"header": "h_label", "field": "name", "type": "text"},
        {"header": "h_d", "field": "date_of_birth", "type": "date", "date_formats": ["%Y-%m-%d"]},
        {"header": "h_c", "field": "stat.c", "type": "int", "stat_kind": "count"},
    ],
    "identity": {"strategy": "composite", "fields": ["name", "date_of_birth"]},
}

HEADER = "h_id,h_label,h_pos,h_m,h_c,h_r,h_a,h_w,h_end,h_comp,h_age"


def table(rows: list[str], header: str = HEADER) -> bytes:
    return ("\n".join([header, *rows]) + "\n").encode()


def row(i: int, pos="ST", m=90, c=1, r=0.5, a="10", w="1k", end="2027-06-30", comp="comp-x", age=20):
    return f"tok-{i},label-{i},{pos},{m},{c},{r},{a},{w},{end},{comp},{age}"


def import_table(session, save_id, content: bytes, *, scope="own_squad", day=date(2030, 1, 1), mapping_id=None):
    batch, dup = service.receive(session, save_id, filename="t.csv", content=content, scope=scope,
                                 max_bytes=10_000_000, game_date=day)
    if dup:
        return batch, dup
    return service.apply(session, save_id, batch.id, mapping_id=mapping_id), False
