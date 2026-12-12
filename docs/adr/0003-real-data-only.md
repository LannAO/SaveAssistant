# ADR-0003 — Real data only

**Context.** The brief forbids inventing FM27 schemas or game data. The user
confirmed (2026-12-12) that functionality will be tested with real `.csv`
exports and that no fictitious data may be created.

**Decision.**
- No fictitious players, clubs, headers, statistics or "sample" CSVs are written,
  in code, fixtures or documentation.
- Parsers are implemented only after the real files are inspected and their
  schemas documented in `docs/data/schemas/`.
- Content-interpreting tests use the user's real exports as fixtures.
- Infrastructure tests (file hashing, rejecting empty or binary input, save
  isolation) use inputs that carry no football content.
- Analytics formula tests may use bare numbers (e.g. 450 minutes, 3 goals) to
  verify arithmetic; these are not presented as players or game data.

**Consequences.** Stage B cannot start until files arrive. Parser coverage is
exactly what the real exports contain — no speculative columns.

**Reconsider when.** Never relaxed without the user's explicit agreement.
