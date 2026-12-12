# ADR-0007 — Mapping-driven, two-step import

**Context.** No real FM27 export has been inspected yet, and the user forbade
fictitious data. The product must still be ready to ingest real files the moment
they arrive.

**Decision.** Import is split: (1) receive + profile any CSV with no assumptions;
(2) apply a declarative, versioned mapping written from the real profile. The
mapping declares canonical fields, types, number/date formats, missing tokens,
suffix multipliers and the identity strategy. No FM header is hard-coded.

**Consequences.** The first real file needs one mapping authored (assisted by the
draft generator and the `profile` CLI). Different FM views and languages are just
different mappings. Old imports stay explained by the mapping version they used.

**Reconsider when.** Real exports show a stable universal format that justifies a
built-in mapping (it would then be shipped as a documented mapping file, tested
against the real fixture).
