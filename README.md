# Save Assistant

An AI Sporting Director for Football Manager 27: it turns real exports from a
save into persistent, traceable sporting intelligence. It advises; the user
decides and acts in the game.

## Status

**Stage A — audit and plan complete. No application code yet.**
Stage B (data ingestion) is waiting on real FM27 `.csv` exports.

## Documentation

- `docs/audit/0001-repository-audit.md` — what exists (nothing) and known risks
- `docs/architecture/overview.md` — proposed architecture
- `docs/data/data-requirements.md` — which real exports are needed
- `docs/plan/implementation-plan.md` — prioritised tasks with acceptance criteria
- `docs/adr/` — architecture decision records

## Ground rules

No fictitious game data is ever created: parsers and content tests are built
only from the user's real exports (ADR-0003).
