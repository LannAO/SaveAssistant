# Implementation Plan — status as of 2026-12-12

| Task | Status |
|---|---|
| T1 Skeleton | Done |
| T2 Save isolation | Done (tested) |
| T3 Import batch & provenance | Done (tested) |
| T4 Schema discovery | Tooling done (`cli profile`, UI profile, draft mapping); **waiting for real files** |
| T5 Squad parser | Done as mapping-driven pipeline; **needs a mapping from a real export** |
| T6 Identity resolution | Done (uid / composite + review queue); strategy per real columns pending |
| T7 Analytics | Done (per-90, percentiles, reliability, confidence, role fit, development) |
| T8 Squad overview | Done (+ depth, contracts, wages, performance, recruitment, competition) |
| T9 Decisions & plans | Done (lifecycle, origins, versioned plan/identity, priorities, monitor) |
| T10 Runtime assistant | Done (provider interface, Claude adapter, tools, validation); live API call untested |
| Frontend | Done (React UI for all areas) |

---

# Original plan — Stage A, Step 4

Each task lists: objective · dependencies · required data · deliverable ·
validation · acceptance criteria. Tasks are vertical where possible. A task
is not "done" until its acceptance criteria pass in CI-equivalent `pytest`.

## Open questions for the user (blocking or shaping)

1. ~~How do you export from FM27?~~ Answered: real `.csv` exports, to be
   provided by the user for testing.
2. Target machine: Windows / macOS / Linux? Is installing Python acceptable,
   or must it ship as a packaged app? (Affects packaging, not architecture.)
3. Which AI provider(s) do you want first for the runtime assistant?
4. Interface language: English, Portuguese, both? (Also affects which FM
   header language we must parse.)

---

## T1 — Project skeleton and conventions  *(can start now)*
- **Objective:** a runnable, testable, empty-of-features backend.
- **Dependencies:** none. **Data:** none.
- **Deliverable:** `pyproject.toml` (Python ≥3.12, FastAPI, SQLAlchemy 2,
  Alembic, Pydantic, pytest, ruff), `save_assistant/core` with config and
  error types, `/health` endpoint, `tests/`, `CONTRIBUTING.md` conventions.
- **Validation:** `pytest`, `ruff check`.
- **Acceptance:** tests pass on a clean clone; app starts with no AI key.

## T2 — Save registry with enforced isolation  *(can start now)*
- **Objective:** the isolation boundary every later feature relies on.
- **Dependencies:** T1. **Data:** none.
- **Deliverable:** `Save` entity, migration, repository requiring `save_id`,
  create/list/get API.
- **Validation:** tests creating two saves and proving no repository call
  can return the other save's rows.
- **Acceptance:** isolation tests pass; migration up/down works on SQLite.

## T3 — Import batch and provenance shell  *(can start now)*
- **Objective:** accept a file, store its hash, size, detected container
  type (CSV / HTML / text / unknown) and produce an import report — with
  **no** schema interpretation yet.
- **Dependencies:** T2. **Data:** none.
- **Deliverable:** `ImportBatch` entity, upload endpoint, duplicate-file
  detection by hash, report model (accepted/rejected/unidentified counts).
- **Validation:** infrastructure-only tests (empty file, non-text bytes,
  same bytes uploaded twice). **No fictitious football data is created** —
  no invented players, headers or statistics. Anything that interprets
  content is tested only against the user's real CSV exports (T4+).
- **Acceptance:** re-uploading the same file is reported, not re-imported;
  unknown formats fail with a readable error.

## T4 — Schema discovery from real exports  *(blocked: needs files #1, #2)*
- **Objective:** document the real formats.
- **Deliverable:** `docs/data/schemas/*.md`, fixtures in `tests/fixtures/`.
- **Acceptance:** every header in the samples is documented with type,
  missing-value convention and unit.

## T5 — Squad attributes + statistics parser  *(blocked on T4)*
- **Objective:** first real vertical slice: import own squad into
  `Player` / `PlayerSnapshot`.
- **Deliverable:** format adapter → canonical rows; row-level validation
  errors in the report; raw row retained.
- **Acceptance:** golden tests on real fixtures; no missing value converted
  to 0; malformed rows reported with line number and reason.

## T6 — Identity resolution v1  *(blocked on T4, file #6)*
- **Objective:** re-importing a later export links to the same players.
- **Deliverable:** strategy chosen per ADR-0004 based on whether a unique ID
  column exists; ambiguous matches queued for manual resolution.
- **Acceptance:** second snapshot of the same squad creates zero new
  players; a deliberately ambiguous case is queued, not merged.

## T7 — Deterministic analytics v1  *(blocked on T5)*
- **Objective:** per-90, positional percentiles, minutes-based reliability
  bands, for the metrics that actually exist in the files.
- **Deliverable:** `analytics` pure functions + `docs/methodology/*.md`
  with formula, inputs, exclusions, limitations, version.
- **Acceptance:** hand-computed expected values; low-minutes players
  flagged rather than ranked; missing inputs yield "not computable".

## T8 — Squad overview service + API  *(blocked on T7)*
- **Objective:** first user-visible intelligence: squad by position group,
  age, contract expiry, minutes, metric percentiles with reliability.
- **Acceptance:** every number traceable to snapshot ids and methodology
  version in the response.

## T9 — Decision and plan records  *(can start after T2)*
- **Objective:** register decisions (origins A/B/C, historical, optional
  justification) and versioned strategic plans.
- **Acceptance:** edits create new versions; history is retrievable;
  decision quality and outcome quality are separate fields.

## T10 — Runtime assistant v1  *(after T8, T9)*
- **Objective:** a conversation that answers squad questions via tools only.
- **Deliverable:** provider interface + one adapter + fake provider,
  context builder, tools wrapping T8/T9 services, conversation persistence.
- **Acceptance:** with the fake provider, tests prove tools are save-scoped
  and the stored answer links to the tool results it used.

Later stages (recruitment, competitive context, finance, tactics entry,
priorities board, What-If, frontend) are planned once T5–T8 show what the
real data supports.
