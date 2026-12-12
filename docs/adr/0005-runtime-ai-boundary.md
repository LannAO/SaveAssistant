# ADR-0005 — Runtime AI behind a provider interface, tools-only data access

**Context.** The runtime Sporting Director must be independent of Claude Code and
of any single provider, and must not invent numbers.

**Decision.** An `LLMProvider` interface with one adapter per provider, chosen by
configuration; credentials from environment/OS keychain, never the database.
The model reaches data only through save-scoped tools wrapping application
services; every stored answer links to the tool results it used. No tool can act
on the game. All non-chat features work with no provider configured.

**Consequences.** Slightly more code than calling one SDK directly; provider swap
and testability (fake provider) come for free.

**Reconsider when.** A required capability can't be expressed through the interface.
