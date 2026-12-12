from save_assistant.assistant.providers.base import LLMProvider
from save_assistant.core.config import Settings
from save_assistant.core.errors import AssistantUnavailable
from save_assistant.core.i18n import tr


def provider_from_settings(settings: Settings) -> LLMProvider:
    if not settings.ai_provider:
        raise AssistantUnavailable(
            tr("No AI provider configured. Set SAVE_ASSISTANT_AI_PROVIDER=anthropic. All non-chat features work without it.")
        )
    if settings.ai_provider == "anthropic":
        from save_assistant.assistant.providers.anthropic_provider import AnthropicProvider

        return AnthropicProvider(
            model=settings.ai_model, effort=settings.ai_effort,
            refusal_fallbacks=settings.ai_refusal_fallbacks,
        )
    raise AssistantUnavailable(tr("Unknown AI provider '{name}'", name=settings.ai_provider))
