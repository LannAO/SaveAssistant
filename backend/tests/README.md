# Tests

Rule (ADR-0003): no fictitious football data.

- Inputs used here are **abstract tokens** (`h_id`, `h_label`, `tok-1`, `7`) that
  test file handling, conversion, identity, persistence and orchestration
  mechanics. They do not imitate Football Manager exports, players, clubs or
  statistics, and they are not documentation of any FM27 format.
- Analytics tests use bare numbers to check arithmetic.
- Real-format tests live in `test_real_exports.py`. They run automatically on
  every real export placed in `tests/fixtures/real/` together with its mapping
  (`<name>.csv` + `<name>.mapping.json`), and are skipped until such files exist.
