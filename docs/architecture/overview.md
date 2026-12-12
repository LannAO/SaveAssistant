# Architecture Overview — Stage A, Step 2

Status: proposed (no code yet). Decisions referenced here are recorded in
`docs/adr/`.

## 1. Shape: a modular monolith

One Python backend process, one local database file per installation, one
web frontend later. Modules are Python packages with explicit public
service interfaces; no module reads another module's tables directly.
No microservices, message bus or agent framework (ADR-0001).

```
save_assistant/
  core/          save registry, config, unit-of-work, errors, provenance
  ingestion/     file detection, format adapters, validation, import reports
  identity/      player identity resolution and manual-merge queue
  domain/        canonical entities (Save, Club, Player, Snapshot, ...)
  analytics/     deterministic metrics: per-90, percentiles, reliability
  intelligence/  squad, tactical, recruitment, finance, development services
  memory/        decisions, recommendations, plans, priorities, retrieval
  assistant/     runtime AI: provider interface, context builder, tools
  api/           FastAPI routers (thin; call services only)
tests/
```

The packages listed above are the *target* layout. They will be created only
when a slice needs them (Section 14 of the brief: no empty modules).

## 2. Layers and dependency rule

```
api  ─────────────►  services (intelligence, memory, ingestion, assistant)
                         │
assistant ── tools ──────┤  (the AI calls the same services as the API)
                         ▼
                 analytics (pure functions, no I/O)
                         │
                         ▼
                 domain + persistence (SQLAlchemy repositories)
```

- `analytics` is pure: data in, numbers + metadata out. No database, no LLM.
  This is where every critical calculation lives and is tested.
- `assistant` never touches the database. It calls registered tools, each of
  which wraps a service method and is scoped to one save.
- `api` and `assistant` are two clients of the same services.

## 3. Core domain entities (initial)

Only what the first slices need; the rest is added when real data justifies it.

| Entity | Purpose |
|---|---|
| `Save` | Isolation boundary. Every other row carries `save_id`. |
| `ImportBatch` | One uploaded file: hash, format, detected schema, game date, row counts, report. |
| `Player` | Stable internal identity within a save. |
| `PlayerAlias` | Source identifiers / name+DOB+nationality observations linked to a `Player`; ambiguous links wait in a review queue. |
| `PlayerSnapshot` | What one import said about one player at one in-game date: attributes, stats, contract, club, positions. Append-only. |
| `Club`, `Competition` | As observed in imports, per save. |
| `StrategicPlan` | Versioned; a change creates a new version, never an overwrite. |
| `Decision` | Lifecycle record: diagnosis → … → learning; origin A/B/C; optional justification. |
| `Recommendation` | What the assistant proposed, the evidence ids and methodology version it used. |

Attribute and stat values are stored as typed columns for fields the
canonical model knows, plus a raw JSON payload of the original row, so no
source information is lost and new fields can be promoted later without
re-import.

## 4. Save isolation

- Every table except global reference data has a non-null `save_id`.
- Repositories require a `save_id` argument; there is no unscoped query API.
- AI tool invocations are bound to the conversation's save at construction;
  the model cannot pass a different `save_id`.
- A test suite asserts cross-save queries return nothing.

## 5. Historical integrity

- Snapshots, decisions, plan versions and recommendations are append-only.
  Corrections are new rows referencing what they supersede.
- "Current state" is a query (latest snapshot per player), not a mutable copy.
- Each derived result records the `methodology_version` that produced it.

## 6. Runtime AI boundary

- `LLMProvider` interface (`complete(messages, tools) -> response`), one
  adapter per provider; configured by environment, key never stored in the DB.
- `ContextBuilder` retrieves by save, entity, topic and time window; it does
  not dump history into the prompt.
- Tools return structured data with provenance; the assistant's answer is
  stored with the tool calls that supported it.
- No tool exists that performs an in-game action (there is no channel to the
  game at all; the app only reads exports).
- The application starts and every non-chat feature works with no AI
  provider configured.

## 7. Testing strategy

- `analytics`: unit tests with hand-computed expected values, including
  missing-value and low-minutes cases.
- `ingestion`: golden-file tests against **real, anonymised-if-needed FM27
  exports** stored in `tests/fixtures/`.
- Persistence: tests on a temporary SQLite database, including save isolation
  and append-only guarantees.
- `assistant`: tests with a fake provider that scripts tool calls, checking
  tool scoping and that numbers in answers come from tool results.

## 8. What is deliberately deferred

Frontend, What-If engine, proactive monitoring, any predictive model,
PostgreSQL, authentication/multi-user. Each is revisited after the slices
it depends on are validated.
