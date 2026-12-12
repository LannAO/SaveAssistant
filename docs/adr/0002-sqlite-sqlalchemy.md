# ADR-0002 — SQLite via SQLAlchemy 2 + Alembic

**Context.** Local, single-user tool; data must persist across sessions and keep
history; possible future hosting.

**Decision.** SQLite file per installation, accessed only through SQLAlchemy 2
repositories, schema managed by Alembic migrations. No SQLite-specific SQL in
domain code. JSON columns used only for the raw source row.

**Alternatives.** PostgreSQL now (install burden for a local tool, no current
need). Flat files / Parquet (no integrity constraints, weak for decision records).

**Consequences.** Zero-install persistence; migrations keep PostgreSQL feasible.
SQLite's limited concurrency is acceptable for one user.

**Reconsider when.** Multi-user, hosted deployment, or measured performance issues.
