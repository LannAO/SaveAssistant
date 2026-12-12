# Schema: FM27 (Portuguese) — Recrutamento › Base de dados de jogadores

First real export inspected (2026-12-12). Mapping:
`backend/tests/fixtures/real/fm27_pt_recrutamento_base_de_dados.mapping.json`
(`fm27-pt-recrutamento-base-de-dados`). Value checks against the file:
`backend/tests/test_real_fm27_pt_recrutamento.py`.

## File
- Original name `recrutamento_base_de_dados_de_jogadores_export_20261212_193507.csv`
  (the timestamp in the name is the real-world export time, **not** the in-game
  date; the in-game date must be entered at import).
- UTF-8 without BOM, `;` delimiter, CRLF, 171 data rows, 13 columns, decimal comma.

## The header line does not describe the columns
Evidence from the profile: the column headed `Salário` holds player names,
`Valor Estimado` holds nation codes, `Jogador` holds weekly wages, and so on.
For every column whose values identify it, the true order is the first 12
headers **reversed**, with `Col13` (an unnamed column) staying last. The mapping
therefore uses `header_mode: "by_position"` and requires this exact header line.
Raw rows are stored as `"[i] <header text>"` so the misleading header is never
shown as the meaning of a value.

| Pos | Header in file | Actual content | Canonical field | Type / notes |
|---|---|---|---|---|
| 0 | Recomendação | status codes: empty, `Les`, `Obs`, `Prt`, `D`, `Des`, `Emp`, `Opç`, `For`, `JL`, `Pro` | `status` | text, kept as exported (meanings not assumed) |
| 1 | Salário | player name | `name` | text, required |
| 2 | Valor Estimado | nation code (`BRA`, `ARG`…) | `nationality` | text |
| 3 | Eficácia | club; `-` for players without club (all have status `JL`/`Pro`/`Prt`) | `club` | `-` = missing |
| 4 | Opinião … valor potencial | positions, e.g. `D/DA (D)`, `MD, M (C)` | `positions` | `fm_notation_pt` — all 171 parse |
| 5 | Opinião … valor actual | age | `age` | int |
| 6 | Idade | stars `4`, `4,5`, `5` | `info.coach_opinion_current_stars` | float — **see open question 1** |
| 7 | Posição | stars `4`, `4,5`, `5` | `info.coach_opinion_potential_stars` | float — **see open question 1** |
| 8 | Clube | always empty | `info.eficacia` | text |
| 9 | Nação | value: `22M € - 26M €`, `950m € - 10M €`, `2,6M €`, `0 €` | `market_value` | money_range, EUR |
| 10 | Jogador | wage: `9,75m € - 11m € p/s`, `140 € - 180 € p/s`, `N/D` | `wage` | money_range, EUR per week |
| 11 | Informação de Estado | integers 8–18, one `-` | `info.recomendacao` | int; `-` = missing |
| 12 | Col13 | `Completa`, `Conhecimento razoável`, `Conhecimento mínimo` | `info.scout_knowledge` | text |

## Number formats
- `M` = million, **`m` = thousand** (case matters). Evidence: ranges such as
  `950m € - 10M €` and `4,5m € - 45m €` are only ordered if `m` < `M`.
- `p/s` = per week; `€` currency. Both are stripped; any other letter left in a
  money cell is reported as `unknown_suffix` instead of being ignored.
- `0 €` is a real zero (free agents' value). `N/D` and `-` are missing.

## Positions (`fm_notation_pt`)
Codes observed: `GR`, `D`, `DA`, `MD`, `M`, `MO`, `PL`; sides `D` (direita),
`E` (esquerda), `C` (centro). `GR` and `MD` never carry a side; `PL` always
carries `(C)`. Translation used for comparison groups: GR→GK, D→D, DA→WB,
MD→DM, M→M, MO→AM, PL→ST (FM's Portuguese localisation).

## Identity
No player ID and no date of birth in this view. Identity is `name +
nationality`. All 171 rows are distinct on that key. It will break if two
players share name and nation (sent to manual review, never merged silently),
and a player who changes nationality would appear as a new player.

## Open questions for the user
1. **Order of the two star columns.** Applying the reversal pattern gives
   position 6 = current, 7 = potential. Their values cannot confirm it (both
   orders produce rows where "potential" is below "current", e.g. Pedro Lima
   5 / 4,5 and Guzmán Rodríguez 4 / 5). Check one player in game and confirm.
2. Meaning of the status codes (column 0) and of the 8–18 number (column 11).
   Kept as exported until confirmed.
3. Does this view offer columns for date of birth or a unique ID? Either would
   make identity much safer across imports.
4. `Eficácia` is empty for every row in this file; is it filled elsewhere?
