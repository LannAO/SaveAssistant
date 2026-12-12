# HTTP API

Base path `/api`. JSON in and out. Interactive docs at `/docs` when the server runs.
Errors always have the shape `{"error": {"code", "message", "details"}}`
(`not_found` 404, `validation_failed` 422, `conflict` 409, `unsupported_file` 415,
`assistant_unavailable` 503).

Every save-owned resource lives under `/api/saves/{save_id}/…`; services refuse
ids that belong to another save (404).

| Method | Path | Area |
|---|---|---|
| GET | `/api/health` |  |
| GET | `/api/saves` | saves |
| POST | `/api/saves` | saves |
| GET | `/api/saves/{save_id}` | saves |
| PATCH | `/api/saves/{save_id}` | saves |
| POST | `/api/saves/{save_id}/imports` | imports |
| GET | `/api/saves/{save_id}/imports` | imports |
| GET | `/api/saves/{save_id}/imports/{batch_id}` | imports |
| GET | `/api/saves/{save_id}/imports/{batch_id}/issues` | imports |
| POST | `/api/saves/{save_id}/imports/{batch_id}/apply` | imports |
| GET | `/api/mappings` | imports |
| POST | `/api/mappings` | imports |
| GET | `/api/saves/{save_id}/identity-reviews` | imports |
| POST | `/api/saves/{save_id}/identity-reviews/{review_id}/resolve` | imports |
| GET | `/api/methodology` | intelligence |
| GET | `/api/saves/{save_id}/squad` | intelligence |
| GET | `/api/saves/{save_id}/squad/depth` | intelligence |
| GET | `/api/saves/{save_id}/squad/contracts` | intelligence |
| GET | `/api/saves/{save_id}/squad/wages` | intelligence |
| GET | `/api/saves/{save_id}/performance` | intelligence |
| GET | `/api/saves/{save_id}/players` | intelligence |
| GET | `/api/saves/{save_id}/players/{player_id}` | intelligence |
| GET | `/api/saves/{save_id}/players/{player_id}/competition-context` | intelligence |
| POST | `/api/saves/{save_id}/players/compare` | intelligence |
| GET | `/api/saves/{save_id}/recruitment` | intelligence |
| GET | `/api/saves/{save_id}/tactics/{name}/analysis` | intelligence |
| POST | `/api/saves/{save_id}/tactics/{name}/what-if` | intelligence |
| GET | `/api/saves/{save_id}/plan/consistency` | intelligence |
| POST | `/api/confidence` | intelligence |
| POST | `/api/saves/{save_id}/documents/{kind}/{name}` | configuration |
| GET | `/api/saves/{save_id}/documents/{kind}/{name}` | configuration |
| GET | `/api/saves/{save_id}/documents/{kind}` | configuration |
| GET | `/api/saves/{save_id}/documents/{kind}/{name}/history` | configuration |
| POST | `/api/saves/{save_id}/role-profiles` | configuration |
| GET | `/api/saves/{save_id}/role-profiles` | configuration |
| PUT | `/api/saves/{save_id}/competition-levels` | configuration |
| GET | `/api/saves/{save_id}/competition-levels` | configuration |
| POST | `/api/saves/{save_id}/decisions` | memory |
| GET | `/api/saves/{save_id}/decisions` | memory |
| GET | `/api/saves/{save_id}/decisions/{decision_id}` | memory |
| POST | `/api/saves/{save_id}/decisions/{decision_id}/entries` | memory |
| POST | `/api/saves/{save_id}/recommendations` | memory |
| GET | `/api/saves/{save_id}/recommendations` | memory |
| POST | `/api/saves/{save_id}/recommendations/{rec_id}/status` | memory |
| POST | `/api/saves/{save_id}/priorities` | memory |
| GET | `/api/saves/{save_id}/priorities` | memory |
| PATCH | `/api/saves/{save_id}/priorities/{priority_id}` | memory |
| POST | `/api/saves/{save_id}/monitor/run` | memory |
| GET | `/api/saves/{save_id}/memory/context` | memory |
| GET | `/api/saves/{save_id}/memory/retrieve` | memory |
| POST | `/api/saves/{save_id}/conversations` | assistant |
| GET | `/api/saves/{save_id}/conversations` | assistant |
| GET | `/api/saves/{save_id}/conversations/{conv_id}` | assistant |
| POST | `/api/saves/{save_id}/conversations/{conv_id}/messages` | assistant |

## Automatic monitoring in responses

`POST /imports/{batch_id}/apply`, `POST /identity-reviews/{id}/resolve` and
`POST /documents/{squad_requirements|strategic_plan}/{name}` include a
`monitor` field: the summary of the monitoring run they triggered, or `null`
when automatic monitoring is disabled (or the import did not complete).

## Language

Send `X-Language: pt` or `X-Language: en` with any request. It selects the
language of error messages and of texts the server writes (import issues,
notes, monitoring priorities). Without the header, or with any other value,
the server answers in English. Stored texts are not re-translated later.
Enumerated values (statuses, scopes, severities…) are always returned in
English; the interface translates them for display.
