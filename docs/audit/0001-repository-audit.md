# Repository Audit — Stage A, Step 1

Date: 2026-12-12
Branch audited: `claude/nice-hopper-fbr7qp`

## Findings

| Item | Observed |
|---|---|
| Local working tree | Empty: no files besides `.git` |
| Git history | No commits on any branch |
| Remote `LannAO/SaveAssistant` | Exists, private, default branch `main`, reported as empty by the GitHub API |
| Source code | None |
| Dependencies / manifests | None (`pyproject.toml`, `package.json`, `requirements.txt` are absent) |
| Existing architecture | None |
| Existing functionality | None |
| Reusable components | None |
| FM27 sample exports | **None.** No CSV, HTML, RTF or TXT exports exist in the repository |
| Tests / CI | None |

## Development environment (cloud container, not the product's runtime)

- Python 3.13, Node 22 available.
- Pre-installed: numpy, pandas 3.x, pydantic 2.x, pytest 9.x.
- FastAPI, SQLAlchemy 2.x and Alembic are reachable on PyPI but not installed.

These are facts about the development container only. The product's target
environment (the user's own machine, OS, Python version) is **not yet known**
and is listed as an open question in `docs/plan/implementation-plan.md`.

## Consequences

1. There is nothing to preserve, migrate or refactor. Every architectural
   decision is new and is recorded as an ADR in `docs/adr/`.
2. There is no real data. Per the engineering rules, no production parser can
   be written yet. The blocking dependency is real FM27 exports
   (see `docs/data/data-requirements.md`).
3. The development order is therefore constrained: Stage A (foundation) can
   proceed; Stage B (data engineering) is blocked on sample files.

## Technical limitations identified

- **The "FM27 CSV export" assumption is unverified.** Through recent Football
  Manager releases, the in-game "Print Screen" / export function of a list
  view has produced **web page (HTML)** or **text** output, not CSV. Whether
  FM27 offers native CSV export is not known to this audit. If it does not,
  the ingestion layer must parse HTML tables (and perhaps text), and any CSV
  the user has will have been produced by an intermediate tool whose behavior
  also needs documenting. This must be confirmed with real files.
- **Player identity.** Whether a stable game identifier (a "Unique ID" style
  column) can be included in the user's exported views is unverified. Identity
  resolution strategy depends heavily on this (see ADR-0004).
- **Tactics are probably not exportable as a table.** Formation, roles, duties
  and instructions will most likely need structured manual entry, or reading
  a tactic file whose format would need to be inspected first. Not assumed.
- **Hidden attributes and potential** are not exposed in normal views and
  must never be inferred as fact.
