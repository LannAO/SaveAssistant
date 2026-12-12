"""Deterministic provider for automated tests. Replays scripted turns.

Not used in production; it exists so the orchestration (tool scoping,
persistence, validation) can be tested without a network call.
"""

from __future__ import annotations

from collections.abc import Callable

from save_assistant.assistant.providers.base import ChatMessage, ProviderResponse, ToolSpec


class ScriptedProvider:
    name = "scripted"

    def __init__(self, script: list[Callable[[list[ChatMessage]], ProviderResponse] | ProviderResponse]):
        self.script = list(script)
        self.calls: list[dict] = []

    def generate(self, *, system: str, messages: list[ChatMessage], tools: list[ToolSpec]) -> ProviderResponse:
        self.calls.append({"system": system, "messages": messages, "tools": [t.name for t in tools]})
        if not self.script:
            raise RuntimeError("ScriptedProvider ran out of turns")
        step = self.script.pop(0)
        return step(messages) if callable(step) else step
