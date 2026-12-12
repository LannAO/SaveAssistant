# Known limitations (2026-12-12)

## Blocked on real data
- **No real FM27 export has been inspected.** No mapping ships with the product.
  Parsers are generic and mapping-driven; real-file validation is pending.
- The FM position-notation parser follows the long-standing FM convention but is
  **unverified for FM27**; mappings must opt in.
- Whether exports include a stable player ID is unknown; without it identity uses
  name + another field and sends ambiguous rows to manual review.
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
