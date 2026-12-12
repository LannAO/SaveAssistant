# Testing

## Backend (`backend/`)
```
pip install -e ".[dev,anthropic]"
python -m pytest
ruff check .
```
- 71 tests (1 skipped until real exports exist), covering: file detection and
  decoding, value conversion, mapping validation, the import pipeline row
  accounting, identity resolution and review, save isolation, migrations,
  analytics arithmetic, intelligence services, decision lifecycle and versioning,
  monitoring de-duplication, assistant orchestration (scripted provider), the
  Anthropic adapter's block conversion (fake client, no network), the HTTP API,
  and the profile CLI.
- Inputs are abstract tokens, never imitation FM data (ADR-0003, `tests/README.md`).
- `tests/test_real_exports.py` runs automatically on files in `tests/fixtures/real/`.

## Frontend (`frontend/`)
```
npm install
npm test          # vitest + Testing Library
npm run build     # type-check + production build
```
- Unit tests for value display (missing ≠ 0), query building and badges.
- A Playwright walkthrough (upload → apply → every page) was run manually during
  development against the built app; it is not yet part of the automated suite.
