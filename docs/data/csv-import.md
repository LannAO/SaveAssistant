# CSV import

## Pipeline

1. **Upload** (`POST /saves/{id}/imports`, form fields `file`, `scope`
   = `own_squad|scouting|other`, optional `game_date`, `label`, `encoding`,
   `delimiter`).
   - Size limit (`SAVE_ASSISTANT_MAX_UPLOAD_BYTES`, default 50 MiB).
   - SHA-256 de-duplication per save: the same bytes are never imported twice.
   - Encoding: BOM → UTF-8/UTF-16; otherwise UTF-8; otherwise cp1252 **with a
     warning**. Files with NUL bytes and no UTF-16 BOM are rejected as binary.
   - Delimiter: sniffed among `, ; TAB |`, or given explicitly.
   - HTML exports are recognised and rejected with a clear message (not yet supported).
   - Rows whose cell count differs from the header are recorded as errors.
   - The file is **profiled** (per column: non-empty count, value kinds, short
     symbols such as `-`, first distinct samples) and stored verbatim.
2. **Mapping**. A mapping (`POST /mappings`) says how each real header maps to a
   canonical field and type. A file is matched automatically when exactly one
   active mapping's required headers are all present; otherwise choose one.
3. **Apply** (`POST /saves/{id}/imports/{batch}/apply`, needs an in-game date).
   For each data row: convert cells → resolve identity → write a snapshot.
   Each row ends as exactly one of **imported / rejected / queued_for_review**.

## Rules

- A declared missing token (e.g. `-`, empty) becomes `null`, never `0`.
- A cell that fails conversion in a non-identity, non-required column is stored
  as `null` with a **warning** issue; the raw text stays in the snapshot's `raw`.
- A failure in an identity or `required` column rejects the row with an **error**.
- Two rows with the same identity in one file: the second is rejected
  (`duplicate_in_file`).
- Headers present in the file but not mapped are listed in the report and kept
  in `raw`; mapped headers missing from the file are listed too.
- Snapshots are append-only; an applied import cannot be applied again.

## Writing a mapping from a real export

1. Upload the export, or run `python -m save_assistant.cli profile export.csv --out docs/data/schemas/<name>.md`.
2. In the UI, use **Draft mapping from this file**: every header becomes an
   `info.<slug>` text column (safe default that keeps everything).
3. Re-assign columns using what the profile shows:

| Canonical field | Use for |
|---|---|
| `name` | player name (required) |
| `source_uid` | a stable game ID column, if the export has one |
| `date_of_birth`, `age`, `nationality` | identity / profile |
| `club`, `competition` | context |
| `positions` (type `position_list`) | position string; set `position_parser` to `fm_notation` (English, unverified) or `fm_notation_pt` (Portuguese, verified on a real export) only after checking the real strings parse |
| `wage`, `market_value`, `asking_price` (type `money`, or `money_range` for estimates like `1M € - 2M €`), `contract_expiry` (type `date`) | economics |
| `status` | availability/status text as exported |
| `attr.<name>` (`int`, or `int_range` for scouting ranges) | attributes |
| `stat.<name>` + `stat_kind` | statistics: `minutes` (exactly one), `appearances`, `count` (per-90 eligible), `rate` (already a rate/%), `rating` |
| `info.<name>` | anything else, kept as typed data |

4. Choose identity: `{"strategy": "source_uid", "fields": ["source_uid"]}` when a
   stable ID exists; otherwise `composite` with `name` plus at least one more
   field (e.g. `date_of_birth`). Name-only matching is refused.
5. Declare number formats seen in the file: `decimal_separator`,
   `thousands_separator`, `suffix_multipliers` per money column (e.g. the
   suffixes the file actually uses), `date_formats` per date column,
   `missing_tokens`.
   Money columns also take `strip_tokens` (currency and unit markers such as
   `€` or `p/s`). Suffixes are case-sensitive (`M` and `m` can differ); a letter
   the mapping does not declare makes the cell an `unknown_suffix` warning.
6. **Check that headers describe their values.** If the profile's samples show
   otherwise (it happened in the first real FM27 export), use
   `header_mode: "by_position"` with `file_header` set to the exact header line
   and a `position` on every column (the UI's **Draft by position** does this).
   Such a mapping only matches files with that exact header line, and raw rows
   are stored with position-prefixed keys.
7. Saving a mapping with an existing name creates a new version; old imports
   keep pointing to the version they used.

Inspected real formats are documented in `docs/data/schemas/`.

## Real-file regression tests

Put `name.csv` + `name.mapping.json` (+ optional `name.expect.json` with exact
counts) in `backend/tests/fixtures/real/`; `test_real_exports.py` runs them.
