# ADR-0006 — Canonical snapshot values as validated JSON beside the raw row

**Context.** FM27 export columns are unknown until real files arrive, and vary by
view. Typed columns for every attribute/statistic would mean guessing the schema
(forbidden) or a migration per new column.

**Decision.** Each `PlayerSnapshot` stores `data` (canonical field → value) and
`raw` (header → original cell text). Core fields have fixed meaning
(`core/fields.py`); attributes and statistics use open namespaces whose type and
`stat_kind` are declared by the versioned mapping that produced the snapshot.

**Alternatives.** Typed wide table (requires invented schema); EAV rows (verbose,
slow to read whole snapshots).

**Consequences.** No migration when a new export column appears; analytics read
metadata from mappings. Cross-snapshot SQL filtering on attribute values is less
convenient (done in Python; fine at single-save scale).

**Reconsider when.** Real exports are stable and a few fields need indexed queries,
or data volume makes Python-side filtering slow.
