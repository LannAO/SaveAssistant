"""Schema mapping definition: how the headers of one *real* export format map
to canonical fields. Mappings are written after inspecting real files
(see docs/data/schemas/), never guessed.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from save_assistant.core.fields import STAT_KINDS, is_valid_field

ValueType = Literal[
    "text", "int", "float", "percent", "money", "money_range", "date", "int_range",
    "position_list", "bool",
]


class ColumnSpec(BaseModel):
    # by_name mappings: the header text in the file. by_position mappings: a
    # descriptive label for the column at ``position`` (the file's header is
    # not trusted, see MappingDefinition.header_mode).
    header: str
    position: int | None = Field(None, ge=0)
    field: str
    type: ValueType
    stat_kind: str | None = None
    # money: unit description for documentation ("per week", "EUR") — not converted
    unit: str | None = None
    # money / numbers: multipliers for suffixes seen in the real file, e.g. {"K": 1000}
    # Case-sensitive: in some FM languages "M" and "m" mean different magnitudes.
    suffix_multipliers: dict[str, float] = Field(default_factory=dict)
    # money: literal tokens removed before parsing (currency symbols, "per week" markers)
    strip_tokens: list[str] = Field(default_factory=list)
    # bool: tokens that mean true / false
    true_tokens: list[str] = Field(default_factory=list)
    false_tokens: list[str] = Field(default_factory=list)
    # date: strptime formats tried in order
    date_formats: list[str] = Field(default_factory=list)
    required: bool = False

    @field_validator("field")
    @classmethod
    def _valid_field(cls, v: str) -> str:
        if not is_valid_field(v):
            raise ValueError(
                f"'{v}' is not a canonical field. Use a core field or attr./stat./info.<name>."
            )
        return v

    @model_validator(mode="after")
    def _stat_kind(self) -> ColumnSpec:
        if self.field.startswith("stat."):
            if self.stat_kind not in STAT_KINDS:
                raise ValueError(f"{self.field}: stat_kind must be one of {sorted(STAT_KINDS)}")
        elif self.stat_kind is not None:
            raise ValueError(f"{self.field}: stat_kind only applies to stat.* fields")
        if self.type == "date" and not self.date_formats:
            raise ValueError(f"{self.header}: date columns need explicit date_formats")
        return self


class IdentitySpec(BaseModel):
    strategy: Literal["source_uid", "composite"]
    fields: list[str]

    @model_validator(mode="after")
    def _check(self) -> IdentitySpec:
        if self.strategy == "source_uid" and self.fields != ["source_uid"]:
            raise ValueError("source_uid strategy uses exactly ['source_uid']")
        if self.strategy == "composite":
            if "name" not in self.fields or len(self.fields) < 2:
                raise ValueError(
                    "composite identity needs 'name' plus at least one more field; "
                    "matching on name alone is not allowed (ADR-0004)"
                )
        return self


class MappingDefinition(BaseModel):
    name: str
    description: str | None = None
    source_notes: str | None = Field(
        None, description="How the real export was produced (view, FM language, menu path)"
    )
    columns: list[ColumnSpec]
    identity: IdentitySpec
    missing_tokens: list[str] = Field(default_factory=lambda: [""])
    decimal_separator: Literal[".", ","] = "."
    thousands_separator: Literal[",", ".", " ", ""] = ""
    position_parser: Literal["raw", "fm_notation", "fm_notation_pt"] = "raw"
    # by_name: columns are found by header text. by_position: the header line
    # of the export does not describe its columns (observed in a real FM27
    # export); the file must have exactly ``file_header`` and columns are read
    # by position.
    header_mode: Literal["by_name", "by_position"] = "by_name"
    file_header: list[str] | None = None
    # What this export is, when the format itself says so (e.g. the squad
    # view is always the user's own squad). Lets a one-step import skip the
    # scope question; the user can still choose another scope.
    default_scope: Literal["own_squad", "scouting", "other"] | None = None

    @model_validator(mode="after")
    def _consistency(self) -> MappingDefinition:
        headers = [c.header for c in self.columns]
        if len(set(headers)) != len(headers):
            raise ValueError("Each header may be mapped only once")
        if self.header_mode == "by_position":
            if not self.file_header:
                raise ValueError("by_position mappings must give file_header (the exact header line)")
            positions = [c.position for c in self.columns]
            if any(p is None for p in positions):
                raise ValueError("by_position mappings must give a position for every column")
            if len(set(positions)) != len(positions):
                raise ValueError("Each position may be mapped only once")
            if max(positions) >= len(self.file_header):
                raise ValueError("A column position is beyond the file_header length")
        elif any(c.position is not None for c in self.columns) or self.file_header:
            raise ValueError("position and file_header are only used with header_mode 'by_position'")
        fields = [c.field for c in self.columns]
        if len(set(fields)) != len(fields):
            raise ValueError("Each canonical field may be mapped only once")
        if "name" not in fields:
            raise ValueError("A mapping must map the player name")
        for f in self.identity.fields:
            if f not in fields:
                raise ValueError(f"Identity field '{f}' is not mapped")
        if self.decimal_separator == self.thousands_separator:
            raise ValueError("decimal and thousands separators must differ")
        return self

    @property
    def required_headers(self) -> list[str]:
        return [c.header for c in self.columns if c.required or c.field in self.identity.fields]

    def matches(self, header: list[str]) -> bool:
        if self.header_mode == "by_position":
            return list(header) == list(self.file_header or [])
        return set(self.required_headers).issubset(header)

    def column_index(self, header: list[str]) -> dict[str, int]:
        """Column label -> index in a row of a file this mapping matches."""
        if self.header_mode == "by_position":
            return {c.header: c.position for c in self.columns}  # type: ignore[misc]
        index = {h: i for i, h in enumerate(header)}
        return {c.header: index[c.header] for c in self.columns if c.header in index}

    def raw_keys(self, header: list[str]) -> list[str]:
        """Keys used to store the raw row. With by_position the file's header
        text is kept but prefixed with the position, because it does not
        describe the cell under it."""
        if self.header_mode == "by_position":
            return [f"[{i}] {h}" for i, h in enumerate(header)]
        return list(header)
