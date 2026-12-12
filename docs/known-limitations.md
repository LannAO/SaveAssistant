# Known limitations (2026-12-12)

## Blocked on real data
- **One real FM27 export has been inspected**: the Portuguese recruitment
  database view (`docs/data/schemas/fm27-pt-recrutamento-base-de-dados.md`).
  It has no statistics, attributes, contract dates, date of birth or player ID.
  Squad, performance (per-90), contract and development analyses still have no
  real export to run on.
- That export's header line does not describe its columns; it is read by
  position. The order of its two coach-opinion star columns is not confirmed.
- The Portuguese position parser is verified on that export (171/171 rows); the
  English one is still unverified for FM27.
- Without ID or date of birth, identity in that view is name + nationality.
- Money/number suffixes, date formats and missing-value tokens must be declared
  from the real files.

## By design (no invented data)
- No league strength coefficients: transferability is only qualitative, from
  user-entered ordinal levels.
- No built-in role → attribute knowledge: role profiles are user-defined.
- No hidden attributes, potential or development forecasts.
- No composite player scores or rankings.
- Squad shortages are judged only against user-configured requirements.

## Not implemented yet
- HTML / text exports (detected and rejected with a message).
- Tactics import from game files (tactics are entered manually).
- Notifications outside the app. (Monitoring runs automatically after imports
  and plan/requirement changes; there is no clock-based schedule.)
- Match-level data and per-competition splits beyond the `competition` column.
- Multi-user, authentication, PostgreSQL deployment (SQLAlchemy keeps it feasible).
- Runtime AI has been tested only with the scripted provider and a fake client;
  no live call to the Anthropic API was made from this environment.

## Configurable defaults that are not validated
Minutes reliability bands (450/1350), percentile pool minimum (5), contract watch
window (365 days), urgent contract window (180 days), staleness bands (30/120
days). All are reported with the results that use them.
