# ADR-0001 — Modular monolith in Python

**Context.** Greenfield repository (see audit). Single local user, analytics-heavy
workload, small team. The brief proposes Python/FastAPI/Pandas.

**Decision.** One Python backend (FastAPI, Pydantic, Pandas/NumPy) organised as
packages with explicit service interfaces. Analytics are pure functions. A
React + TypeScript frontend comes later, talking to a documented HTTP API.

**Alternatives.** Microservices (no scaling or team-boundary need; adds failure
modes). Desktop-only app with no API (blocks a web UI and makes the AI and UI
diverge). Node backend (weaker numerical ecosystem).

**Consequences.** Simple deployment and debugging; module boundaries must be
kept by convention and review, not by process isolation.

**Reconsider when.** Multiple concurrent users or a hosted deployment is required.
