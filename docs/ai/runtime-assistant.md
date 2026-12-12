# Runtime AI: the Sporting Director

This is a product feature, independent of Claude Code. The application runs and
every non-chat feature works with no AI provider configured.

## Components (`backend/save_assistant/assistant/`)

| Module | Responsibility |
|---|---|
| `providers/base.py` | Provider-neutral message blocks and the `LLMProvider` interface |
| `providers/anthropic_provider.py` | Claude adapter (the only module importing the Anthropic SDK) |
| `providers/scripted.py` | Deterministic provider for tests |
| `tools.py` | Save-scoped tools wrapping application services |
| `prompt.py` | Persona and rules; compact club context per turn |
| `validation.py` | Flags numbers in answers that no tool returned |
| `director.py` | Manual tool loop, persistence of messages and tool calls |

## Configuration

| Variable | Default | Meaning |
|---|---|---|
| `SAVE_ASSISTANT_AI_PROVIDER` | unset | `anthropic` to enable chat |
| `SAVE_ASSISTANT_AI_MODEL` | `claude-opus-5-5` | model id |
| `SAVE_ASSISTANT_AI_EFFORT` | `high` | `low…max` |
| `SAVE_ASSISTANT_AI_MAX_TOOL_ROUNDS` | `8` | tool rounds per message |
| `SAVE_ASSISTANT_AI_REFUSAL_FALLBACKS` | `1` | server-side fallback on refusals (`fallbacks: "default"`) |

Credentials are resolved by the Anthropic SDK (`ant auth login`, or
`ANTHROPIC_API_KEY`). They are never stored in the database.
Install the extra: `pip install -e "backend[anthropic]"`.

## Boundaries

- Tools are bound to the conversation's save; no tool takes a `save_id`.
- Tools read intelligence or write memory records (recommendations, decisions
  the user states, priorities). There is no tool that acts on the game, and the
  application has no channel to Football Manager.
- Every tool call is stored (`tool_call_records`) with input, output or error.
- Tool errors are returned to the model as error results; the loop continues.
- Provider-specific blocks (e.g. thinking) are stored as `provider_opaque` and
  replayed unchanged to the same provider; other providers ignore them.
- Answers are checked for numbers absent from tool outputs; the UI shows them as
  "not found in any tool result".

## Context retrieval

Each turn gets a compact `club_context` (save, latest in-game date, squad size,
imports, current identity and plan versions, open priorities). Detailed data is
pulled on demand through tools, including `retrieve_memory` (decisions and
recommendations filtered by topic and players, bounded by `limit`). Items are
labelled `current_state`, `human_input`, `historical_record`,
`ai_interpretation` or `derived`; past assessments carry a re-check warning.

## Adding a provider

Implement `generate(system, messages, tools) -> ProviderResponse` converting the
neutral blocks, register it in `providers/__init__.py`. Nothing else changes.
