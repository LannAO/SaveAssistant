# Data Requirements — Stage A, Step 3

No production parser will be written until real FM27 export files have been
inspected. This document says what is needed and why.

## 1. Export format

**Confirmed by the user (2026-12-12): input is real `.csv` exports.** The
project will not create fictitious or synthetic football data of any kind;
parsers are built and tested only against those real files. The questions
below remain useful to document how the CSVs were produced.

### Original question: how does FM27 export?

Please confirm which of these you actually use:

- [ ] Native CSV export from a player list view (if FM27 offers it — please
      tell me the menu path).
- [ ] "Print screen" to **Web Page (.html)**.
- [ ] "Print screen" to **Text file (.txt / .rtf)**.
- [ ] A third-party tool or script that converts to CSV (name it; its output
      format then becomes part of the documented schema).

## 2. Files requested (priority order)

Send the files exactly as the game produced them. Do not open and re-save in
Excel: it changes encoding, delimiters, number and date formats.

| # | Export | Needed for | Priority |
|---|---|---|---|
| 1 | Own squad — **attributes** view | Squad Intelligence, role suitability | Blocking |
| 2 | Own squad — **season statistics** view (same players, ideally same game date) | Performance analytics, per-90 | Blocking |
| 3 | Own squad — contracts/wages view (wage, expiry, value) | Squad economics, succession | High |
| 4 | Scouting / player search — attributes, 20+ players across 2+ leagues | Recruitment, identity resolution | High |
| 5 | Scouting / player search — statistics for the same players | Competitive context | High |
| 6 | The **same view** as #1 or #2 exported again later in the save (e.g. one month later) | Snapshots, development tracking, identity stability | High |
| 7 | One goalkeeper-heavy stats export | GK metrics | Medium |
| 8 | Club finances screen (any exportable form) | Financial Intelligence | Medium |
| 9 | League table / competition view | Competitive context | Medium |
| 10 | Tactic: a screenshot of the tactics screen, and the tactic file if you save one | Decide whether tactics can be imported or must be entered | Medium |

## 3. Per file, please tell me

- The in-game date when exported.
- Your FM27 language setting (column headers and number/date formats change).
- Which view you used, and whether it is a default or custom view.
- Whether you added a unique-ID column to the view (if FM27 offers one, add it —
  it is the single most valuable column for identity resolution).

## 4. What I will document from the files

For each export type, in `docs/data/schemas/<export>.md`: encoding, delimiter
or markup structure, every header verbatim, value formats (heights, wages per
week/month/year, currency symbols, `-` for missing, ranges like `12-15` when
scouting knowledge is partial, position strings such as `D (RL), WB (L)`),
and which columns are absent in which view.

## 5. Privacy

Exports contain only fictional or licensed game data, but if you prefer, you
can rename your save/club; nothing in the parsers will depend on the club name.
