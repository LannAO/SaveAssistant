"""Application configuration, read from environment variables.

Nothing here is football data. Analytical thresholds that are configurable
defaults (not validated constants) are documented in docs/methodology/.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field


def _env(name: str, default: str | None = None) -> str | None:
    value = os.environ.get(name)
    return value if value not in (None, "") else default


@dataclass(frozen=True)
class AnalyticsDefaults:
    """Configurable defaults. They are *operating choices*, not football truths.

    Every result that depends on them reports the values that were used.
    """

    # Minutes bands used to describe sample reliability of per-90 metrics.
    reliability_low_below_minutes: int = 450
    reliability_high_from_minutes: int = 1350
    # Minimum comparison pool size before a percentile is reported.
    min_percentile_pool: int = 5
    # Contract watch window (days before expiry, in-game calendar).
    contract_watch_days: int = 365
    # Within this many days a contract-watch priority is raised as "high".
    contract_urgent_days: int = 180


@dataclass(frozen=True)
class Settings:
    database_url: str = "sqlite:///./save_assistant.db"
    max_upload_bytes: int = 50 * 1024 * 1024
    ai_provider: str | None = None  # "anthropic" or None (assistant disabled)
    ai_model: str = "claude-opus-5-5"
    ai_effort: str = "high"
    ai_max_tool_rounds: int = 8
    ai_refusal_fallbacks: bool = True
    cors_origins: tuple[str, ...] = ("http://localhost:5173",)
    # Re-run deterministic monitoring after data or configuration changes.
    auto_monitor: bool = True
    analytics: AnalyticsDefaults = field(default_factory=AnalyticsDefaults)

    @classmethod
    def from_env(cls) -> Settings:
        origins = _env("SAVE_ASSISTANT_CORS_ORIGINS", "http://localhost:5173") or ""
        return cls(
            database_url=_env("SAVE_ASSISTANT_DATABASE_URL", cls.database_url) or cls.database_url,
            max_upload_bytes=int(_env("SAVE_ASSISTANT_MAX_UPLOAD_BYTES", str(cls.max_upload_bytes))),
            ai_provider=_env("SAVE_ASSISTANT_AI_PROVIDER"),
            ai_model=_env("SAVE_ASSISTANT_AI_MODEL", cls.ai_model) or cls.ai_model,
            ai_effort=_env("SAVE_ASSISTANT_AI_EFFORT", cls.ai_effort) or cls.ai_effort,
            ai_max_tool_rounds=int(_env("SAVE_ASSISTANT_AI_MAX_TOOL_ROUNDS", "8")),
            ai_refusal_fallbacks=_env("SAVE_ASSISTANT_AI_REFUSAL_FALLBACKS", "1") != "0",
            cors_origins=tuple(o.strip() for o in origins.split(",") if o.strip()),
            auto_monitor=_env("SAVE_ASSISTANT_AUTO_MONITOR", "1") != "0",
        )
