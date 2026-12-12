"""Provider-neutral conversation model and the LLM provider interface.

Blocks (stored in ConversationMessage.blocks):
- {"type": "text", "text": str}
- {"type": "tool_call", "id": str, "name": str, "input": dict}
- {"type": "tool_result", "tool_call_id": str, "content": str, "is_error": bool}
- {"type": "provider_opaque", "provider": str, "payload": dict}
  (e.g. thinking blocks that must be replayed unchanged to the same provider;
  other providers ignore them)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol


@dataclass
class ToolSpec:
    name: str
    description: str
    input_schema: dict


@dataclass
class ChatMessage:
    role: str  # "user" | "assistant"
    blocks: list[dict]


@dataclass
class ProviderResponse:
    blocks: list[dict]  # assistant blocks in provider-neutral form
    stop_reason: str  # "end_turn" | "tool_use" | "max_tokens" | "refusal" | other
    model: str | None = None
    usage: dict = field(default_factory=dict)
    refusal_details: dict | None = None

    @property
    def tool_calls(self) -> list[dict]:
        return [b for b in self.blocks if b["type"] == "tool_call"]

    @property
    def text(self) -> str:
        return "\n".join(b["text"] for b in self.blocks if b["type"] == "text").strip()


class LLMProvider(Protocol):
    name: str

    def generate(
        self, *, system: str, messages: list[ChatMessage], tools: list[ToolSpec]
    ) -> ProviderResponse: ...
