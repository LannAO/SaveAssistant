# Schema: FM27 (Portuguese) — Plantel › Equipa principal (all columns)

First real export inspected (2026-12-13). Built-in mapping:
`backend/save_assistant/ingestion/builtin_mappings/fm27_pt_plantel_equipa_principal.json`
(`fm27-pt-plantel-equipa-principal`), copied to `backend/tests/fixtures/real/`.
Value checks: `backend/tests/test_real_fm27_pt_plantel.py`.

## File
- Original name `plantel_equipa_principal_export_20261212_223401.csv` (real-world
  export time, not the in-game date).
- UTF-8, `;` delimiter, CRLF, 39 data rows, **229 columns**.
- Decimal comma in most columns (`6,90`, `0,35`), but some computed columns use a
  decimal point (`221.5`, `0.33`, `2.05`). With no thousands separator in this
  view both read correctly.
- Money cells use a no-break space before `€` (`-1 €`).
- Duplicate header name `Moral` (recorded as a header warning; both columns are
  read by position, so nothing is lost).

## The header line is reversed
Same pattern as the recruitment view: the first 228 headers, read in reverse
order, describe the data columns 0..227; the unnamed `Col229` stays last.
Every column whose values identify it confirms this (names under `Jogador`
reversed, positions, ages, dates of birth, heights `1,90 m`, contract dates,
attributes 1–20, `Sim/Não` for `É newgen`, injury text, money ranges).
The mapping uses `header_mode: "by_position"` with the exact header line.

## Identity
`name + date_of_birth` (date of birth is present in this view). Nationality is a
full country name here (`Brasil`), while the recruitment view uses codes
(`BRA`); a player appearing in both views therefore goes to the identity review
queue instead of being merged silently.

## Mapping notes
- Core: `status`, `name`, `positions`, `age`, `nationality`, `height_cm`
  (`1,90 m` × 100), `contract_expiry`, `date_of_birth`, `competition`, `club`,
  `market_value` (`Valor Estimado`, range), `asking_price` (`Preço exigido`).
- 56 attributes as `attr.*` (technical, mental, physical, goalkeeping and the
  hidden ones shown in this view).
- Statistics as `stat.*`: totals are `count`, values already per game / per 90 /
  percentages are `rate`, `Minutos` is `minutes`, `Jogos a titular` is
  `appearances`, `Média de desempenho` is `rating`.
- Team results (wins, draws, team goals), career totals (`Jogos DS`, `AT League
  …`), reputation, ability numbers (`C.A.`, `C.P.`, `R.A.`, `RM`, `Pts LT`) and
  text columns (morale, satisfaction, injuries, pros/cons) are `info.*`.
- Kept as exported, not interpreted: `Valor` (`info.valor_raw`: `1,8M €`,
  `0 €`, `-1 €` — the meaning of `-1 €` is not known), `Presenças`
  (`info.appearances_raw`, `0 (1)` = starts (sub appearances) as shown), `Ver`
  (`stat.ver`, likely red cards — not confirmed).
- Empty in this file, mapped as text so future values are kept: role
  suitability, condition, match sharpness, the first `Moral`, last 5 games,
  `Eficácia`, form columns.
- Not mapped: `Col229` (unnamed; per-game decimals, meaning unknown). Its raw
  values are stored with every snapshot.

## Not in this view
- **Wage** (`Salário`) is absent, so the wage structure stays empty (missing is
  not zero). Add the wage column to the view to fill it.
