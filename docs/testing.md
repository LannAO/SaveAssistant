# Testing

## Backend (`backend/`)
```
pip install -e ".[dev,anthropic]"
python -m pytest
ruff check .
```
- 73 tests (1 skipped until real exports exist), covering: file detection and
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

### End-to-end (Playwright)
```
npm run e2e
```
Builds the app, starts the real backend on port 8765 with a fresh temporary
database, and in Chromium: creates a save, uploads and applies a token table,
checks the import report and the automatic monitoring summary, visits every
page, checks the raised contract priorities, opens a player, and checks that
an HTML file is rejected with its explanation. Any browser error fails the
test. Fixtures are abstract tokens (`frontend/e2e/fixtures/`). See
`frontend/e2e/README.md`.

## Continuous integration
`.github/workflows/ci.yml` runs ruff, pytest, vitest and the e2e suite on
every push and pull request.
