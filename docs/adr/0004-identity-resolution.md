# ADR-0004 — Player identity resolution deferred to real exports

**Context.** Duplicate players corrupt every historical analysis. Names are not
unique. Whether the user's CSVs contain a stable game identifier is unknown.

**Decision.** Each save has its own internal `player_id`. Source evidence is
stored as aliases. The concrete matching rule is chosen after inspecting the
real CSVs:
- If a stable game ID column exists: match on it exclusively.
- If not: match only on a combination the files actually contain (e.g. name +
  date of birth + nationality), and send any non-unique or partial match to a
  manual-resolution queue. Never auto-merge on name alone.

**Consequences.** Some manual work may be needed without an ID column; in
exchange, no silent wrong merges.

**Reconsider when.** Real files are inspected (this ADR will be amended).
