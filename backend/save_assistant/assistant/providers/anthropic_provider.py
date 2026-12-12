"""Anthropic (Claude) adapter. The only module that imports the Anthropic SDK.

Credentials are resolved by the SDK from the environment (ANTHROPIC_API_KEY,
or an `ant auth login` profile). They are never stored in the database.
"""

from __future__ import annotations

from save_assistant.assistant.providers.base import ChatMessage, ProviderResponse, ToolSpec
from save_assistant.core.errors import AssistantUnavailable
from save_assistant.core.i18n import tr

FALLBACK_BETA = "server-side-fallback-2026-07-01"


class AnthropicProvider:
    name = "anthropic"

    def __init__(self, model: str, effort: str = "high", refusal_fallbacks: bool = True,
                 max_tokens: int = 16000, client=None):
        if client is None:
            try:
                import anthropic
            except ImportError as exc:  # pragma: no cover
                raise AssistantUnavailable(
                    tr("The 'anthropic' package is not installed (pip install save-assistant[anthropic]).")
                ) from exc
            client = anthropic.Anthropic()
        self.client = client
        self.model = model
        self.effort = effort
        self.refusal_fallbacks = refusal_fallbacks
        self.max_tokens = max_tokens

    # ---- neutral -> API
    def _to_api(self, messages: list[ChatMessage]) -> list[dict]:
        out = []
        for m in messages:
            content = []
            for b in m.blocks:
                t = b["type"]
                if t == "text":
                    content.append({"type": "text", "text": b["text"]})
                elif t == "tool_call":
                    content.append({"type": "tool_use", "id": b["id"], "name": b["name"], "input": b["input"]})
                elif t == "tool_result":
                    content.append({"type": "tool_result", "tool_use_id": b["tool_call_id"],
                                    "content": b["content"], "is_error": b.get("is_error", False)})
                elif t == "provider_opaque" and b.get("provider") == self.name:
                    content.append(b["payload"])
            if content:
                out.append({"role": m.role, "content": content})
        return out

    # ---- API -> neutral
    def _from_api(self, content) -> list[dict]:
        blocks = []
        for c in content:
            if c.type == "text":
                blocks.append({"type": "text", "text": c.text})
            elif c.type == "tool_use":
                blocks.append({"type": "tool_call", "id": c.id, "name": c.name, "input": dict(c.input)})
            else:
                # thinking / fallback / other blocks: keep verbatim for exact replay
                blocks.append({"type": "provider_opaque", "provider": self.name,
                               "payload": c.model_dump(mode="json", exclude_none=True)})
        return blocks

    def generate(self, *, system: str, messages: list[ChatMessage], tools: list[ToolSpec]) -> ProviderResponse:
        import anthropic

        params = dict(
            model=self.model,
            max_tokens=self.max_tokens,
            system=system,
            messages=self._to_api(messages),
            tools=[{"name": t.name, "description": t.description, "input_schema": t.input_schema} for t in tools],
            output_config={"effort": self.effort},
        )
        try:
            if self.refusal_fallbacks:
                resp = self.client.beta.messages.create(betas=[FALLBACK_BETA], fallbacks="default", **params)
            else:
                resp = self.client.messages.create(**params)
        except anthropic.AuthenticationError as exc:
            raise AssistantUnavailable(tr("AI provider rejected the credentials.")) from exc
        except anthropic.RateLimitError as exc:
            raise AssistantUnavailable(tr("AI provider rate limit reached; try again shortly.")) from exc
        except anthropic.APIStatusError as exc:
            raise AssistantUnavailable(tr("AI provider error {code}.", code=exc.status_code)) from exc
        except anthropic.APIConnectionError as exc:
            raise AssistantUnavailable(tr("Could not reach the AI provider.")) from exc
        refusal = None
        if resp.stop_reason == "refusal" and getattr(resp, "stop_details", None):
            refusal = resp.stop_details.model_dump(mode="json")
        return ProviderResponse(
            blocks=self._from_api(resp.content),
            stop_reason=resp.stop_reason or "end_turn",
            model=getattr(resp, "model", None),
            usage=resp.usage.model_dump(mode="json") if getattr(resp, "usage", None) else {},
            refusal_details=refusal,
        )
