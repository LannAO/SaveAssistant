# Decision and memory model

Structured save memory lives in the database, not in chat history.

| Memory | Where |
|---|---|
| Save memory | `saves`, `import_batches` (provenance, in-game dates), `player_snapshots` |
| Club memory | `versioned_documents` kind `sporting_identity`, `squad_requirements`; `competition_levels`; `role_profiles` |
| Squad memory | `players`, `player_aliases`, append-only `player_snapshots` (attributes, stats, contract per date) |
| Tactical memory | `versioned_documents` kind `tactical_setup` (one name per tactic, versions kept) |
| Recruitment memory | scouting snapshots, `recommendations` (topic recruitment), `decisions` (transfer/loan categories) |
| Decision memory | `decisions` + append-only `decision_entries`; `recommendations` + `recommendation_events` |
| Strategic memory | `versioned_documents` kind `strategic_plan`; objectives with status; `priorities` + `priority_events` |
| Conversation | `conversations`, `conversation_messages`, `tool_call_records` |

## Integrity
- Snapshots, document versions, decision entries, recommendation and priority
  events are never updated in place. A correction to a decision stage is a new
  entry with `supersedes_id`; both remain visible.
- "Current" is always a query: latest snapshot, highest document version, latest
  recommendation event.
- Recommendations store the methodology versions in force when they were made.

## Decision lifecycle
Stages: `diagnosis`, `projection`, `recommendation`, `human_decision`,
`monitoring`, `outcome_evaluation`, `learning` — each with a validated schema.

Origins: `ai_accepted`, `ai_modified`, `ai_rejected` (require a recommendation;
the recommendation's status is updated by event) and `independent` (no
recommendation). `is_retroactive` marks decisions made before the app was used.
A justification is optional everywhere.

Outcome evaluation keeps separate: `decision_quality` (with a rationale judged on
what was known at the time), `execution_quality`, `outcome_quality`,
`external_circumstances`.

## Learning without self-modification
Lessons are recorded as `learning` entries. Nothing rewrites formulas or
thresholds automatically; methodology changes are code changes with a version
bump and tests.

## Priorities and monitoring
`POST /saves/{id}/monitor/run` turns deterministic findings (contract watch,
contract dates before the export date, depth shortages against user
requirements, plan contradictions) into priorities keyed by `dedupe_key`.
Identical evidence is not re-raised; changed evidence refreshes the item
(with an event); a dismissed item is not recreated unless the evidence changes.

Monitoring also runs **automatically** after every event that can change its
findings: a successful import, a resolved identity review, and a new version
of `squad_requirements` or `strategic_plan`. Those responses carry a `monitor`
summary (`trigger`, `created`, `refreshed`, `unchanged`). Because of
de-duplication, automatic and manual runs never create duplicates. Disable with
`SAVE_ASSISTANT_AUTO_MONITOR=0`. There is no clock-based schedule: findings
only change when data or configuration change.
