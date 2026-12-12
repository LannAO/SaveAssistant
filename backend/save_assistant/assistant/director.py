"""Sporting Director orchestration: manual tool loop with persistence."""

from __future__ import annotations

import json

from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from save_assistant.assistant.prompt import build_system_prompt
from save_assistant.assistant.providers.base import ChatMessage, LLMProvider
from save_assistant.assistant.tools import BY_NAME, TOOLS, ToolContext
from save_assistant.assistant.validation import unverified_numbers
from save_assistant.core.config import AnalyticsDefaults
from save_assistant.core.errors import SaveAssistantError
from save_assistant.memory.retrieval import club_context
from save_assistant.persistence.models import Conversation, ConversationMessage, ToolCallRecord
from save_assistant.persistence.repo import get_owned, require_save, scoped

MAX_RESULT_CHARS = 60000


def start_conversation(session: Session, save_id: str, title: str | None, provider: str | None) -> Conversation:
    require_save(session, save_id)
    conv = Conversation(save_id=save_id, title=title, provider=provider)
    session.add(conv)
    session.flush()
    return conv


def _history(session: Session, save_id: str, conv_id: str) -> list[ChatMessage]:
    rows = session.scalars(
        scoped(ConversationMessage, save_id)
        .where(ConversationMessage.conversation_id == conv_id)
        .order_by(ConversationMessage.seq)
    )
    return [ChatMessage(r.role, r.blocks) for r in rows]


def _append(session, save_id, conv_id, role, blocks, validation=None):
    seq = session.scalar(
        select(func.coalesce(func.max(ConversationMessage.seq), 0)).where(
            ConversationMessage.conversation_id == conv_id
        )
    )
    session.add(ConversationMessage(save_id=save_id, conversation_id=conv_id, seq=seq + 1,
                                    role=role, blocks=blocks, validation=validation))
    session.flush()


def run_tool(ctx: ToolContext, name: str, raw_input: dict) -> tuple[dict | None, str | None]:
    tool = BY_NAME.get(name)
    if tool is None:
        return None, f"Unknown tool '{name}'"
    try:
        args = tool.args.model_validate(raw_input or {})
    except ValidationError as exc:
        return None, f"Invalid input: {exc}"
    try:
        with ctx.session.begin_nested():
            return tool.handler(ctx, args), None
    except SaveAssistantError as exc:
        return None, exc.message
    except Exception as exc:  # noqa: BLE001 - report to the model, keep the loop alive
        return None, f"Tool failed: {type(exc).__name__}: {exc}"


def chat(
    session: Session, save_id: str, conversation_id: str, user_text: str,
    provider: LLMProvider, cfg: AnalyticsDefaults, max_rounds: int = 8,
) -> dict:
    conv = get_owned(session, Conversation, save_id, conversation_id)
    ctx = ToolContext(session, save_id, cfg, conv.id)
    _append(session, save_id, conv.id, "user", [{"type": "text", "text": user_text}])
    system = build_system_prompt(club_context(session, save_id))
    specs = [t.spec() for t in TOOLS]
    tool_outputs: list = []
    trace: list[dict] = []
    final = None
    for _ in range(max_rounds):
        messages = _history(session, save_id, conv.id)
        resp = provider.generate(system=system, messages=messages, tools=specs)
        _append(session, save_id, conv.id, "assistant", resp.blocks)
        if resp.stop_reason == "refusal":
            final = resp
            break
        calls = resp.tool_calls
        if not calls:
            final = resp
            break
        results = []
        for call in calls:
            output, error = run_tool(ctx, call["name"], call["input"])
            session.add(ToolCallRecord(save_id=save_id, conversation_id=conv.id, tool_name=call["name"],
                                       tool_input=call["input"], output=output, error=error))
            trace.append({"tool": call["name"], "input": call["input"], "error": error})
            if output is not None:
                tool_outputs.append(output)
            content = json.dumps(output, ensure_ascii=False, default=str) if error is None else error
            if len(content) > MAX_RESULT_CHARS:
                content = content[:MAX_RESULT_CHARS] + "…(truncated)"
            results.append({"type": "tool_result", "tool_call_id": call["id"],
                            "content": content, "is_error": error is not None})
        _append(session, save_id, conv.id, "user", results)
    if final is None:
        text = "I stopped after the maximum number of tool rounds without a final answer."
        status = "max_rounds"
    elif final.stop_reason == "refusal":
        text = "The AI provider declined this request."
        status = "refusal"
    else:
        text = final.text
        status = final.stop_reason
    validation = {"unverified_numbers": unverified_numbers(text, tool_outputs, user_text),
                  "tool_calls": len(trace), "status": status}
    last = session.scalars(
        scoped(ConversationMessage, save_id)
        .where(ConversationMessage.conversation_id == conv.id, ConversationMessage.role == "assistant")
        .order_by(ConversationMessage.seq.desc())
    ).first()
    if last is not None:
        last.validation = validation
    session.flush()
    return {"conversation_id": conv.id, "answer": text, "tool_trace": trace, "validation": validation}


def transcript(session: Session, save_id: str, conversation_id: str) -> list[dict]:
    get_owned(session, Conversation, save_id, conversation_id)
    out = []
    for r in session.scalars(
        scoped(ConversationMessage, save_id)
        .where(ConversationMessage.conversation_id == conversation_id)
        .order_by(ConversationMessage.seq)
    ):
        visible = [b for b in r.blocks if b["type"] in ("text", "tool_call")]
        if r.role == "user" and all(b["type"] == "tool_result" for b in r.blocks):
            continue
        if not visible:
            continue
        out.append({"seq": r.seq, "role": r.role, "blocks": visible, "validation": r.validation,
                    "created_at": r.created_at.isoformat()})
    return out
