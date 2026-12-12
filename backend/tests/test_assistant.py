from datetime import date
from types import SimpleNamespace

from sqlalchemy import select

from save_assistant.assistant import director
from save_assistant.assistant.providers.anthropic_provider import AnthropicProvider
from save_assistant.assistant.providers.base import ChatMessage, ProviderResponse
from save_assistant.assistant.providers.scripted import ScriptedProvider
from save_assistant.assistant.tools import TOOLS
from save_assistant.assistant.validation import unverified_numbers
from save_assistant.ingestion import service
from save_assistant.persistence.models import Recommendation, ToolCallRecord
from tests.tokens import UID_MAPPING, import_table, row, table


def call(name, inp, cid="c1"):
    return ProviderResponse([{"type": "tool_call", "id": cid, "name": name, "input": inp}], "tool_use")


def text(t):
    return ProviderResponse([{"type": "text", "text": t}], "end_turn")


def test_no_tool_accepts_save_id():
    for t in TOOLS:
        assert "save_id" not in t.spec().input_schema.get("properties", {})


def test_chat_uses_tools_scoped_to_conversation_save(session, save, other_save, cfg):
    service.create_mapping(session, UID_MAPPING)
    import_table(session, save.id, table([row(1, c=7, m=90)]), day=date(2030, 1, 1))
    import_table(session, other_save.id, table([row(5), row(6)]), day=date(2030, 1, 1))
    conv = director.start_conversation(session, save.id, "t", "scripted")
    provider = ScriptedProvider([
        call("get_squad_overview", {}),
        lambda msgs: text("Your squad has 1 player with 7.0 per 90 and 999 unicorns."),
    ])
    out = director.chat(session, save.id, conv.id, "How big is my squad?", provider, cfg)
    assert out["tool_trace"][0]["tool"] == "get_squad_overview" and out["tool_trace"][0]["error"] is None
    rec = session.scalars(select(ToolCallRecord)).one()
    assert rec.output["summary"]["count"] == 1  # not the other save's 2 players
    assert out["validation"]["unverified_numbers"] == [999.0]
    transcript = director.transcript(session, save.id, conv.id)
    assert [m["role"] for m in transcript] == ["user", "assistant", "assistant"]


def test_tool_errors_are_returned_to_model_not_raised(session, save, cfg):
    conv = director.start_conversation(session, save.id, None, None)
    provider = ScriptedProvider([
        call("get_player_profile", {"player_id": "missing"}),
        call("no_such_tool", {}, "c2"),
        text("done"),
    ])
    out = director.chat(session, save.id, conv.id, "q", provider, cfg)
    assert all(t["error"] for t in out["tool_trace"])
    last_user = provider.calls[-1]["messages"][-1]
    assert last_user.blocks[0]["is_error"] is True


def test_register_recommendation_tool(session, save, cfg):
    conv = director.start_conversation(session, save.id, None, None)
    provider = ScriptedProvider([
        call("register_recommendation", {"topic": "squad", "summary": "s", "problem": "p", "rationale": "r",
                                         "confidence": "low", "confidence_reasons": ["small sample"],
                                         "evidence": ["snapshot x"]}),
        text("Recorded."),
    ])
    director.chat(session, save.id, conv.id, "q", provider, cfg)
    rec = session.scalars(select(Recommendation)).one()
    assert rec.save_id == save.id and rec.conversation_id == conv.id and rec.author == "assistant"


def test_max_rounds_stops(session, save, cfg):
    conv = director.start_conversation(session, save.id, None, None)
    provider = ScriptedProvider([call("get_club_context", {}, f"c{i}") for i in range(3)])
    out = director.chat(session, save.id, conv.id, "q", provider, cfg, max_rounds=3)
    assert out["validation"]["status"] == "max_rounds"


def test_unverified_numbers():
    assert unverified_numbers("He has 12.5 and 3 and 44", [{"a": 12.5}], "44?") == []
    assert unverified_numbers("value 13.1", [{"a": 12.5}]) == [13.1]


def test_anthropic_adapter_roundtrip_without_network():
    class Block(SimpleNamespace):
        def model_dump(self, **_):
            return {"type": self.type, "thinking": "", "signature": "sig"}

    captured = {}

    class FakeMessages:
        def create(self, **params):
            captured.update(params)
            return SimpleNamespace(
                content=[Block(type="thinking"), SimpleNamespace(type="text", text="hi"),
                         SimpleNamespace(type="tool_use", id="t1", name="get_club_context", input={})],
                stop_reason="tool_use", model="m", usage=None)

    client = SimpleNamespace(beta=SimpleNamespace(messages=FakeMessages()))
    p = AnthropicProvider(model="claude-opus-5-5", client=client)
    resp = p.generate(system="s", messages=[ChatMessage("user", [{"type": "text", "text": "q"}])],
                      tools=[TOOLS[0].spec()])
    assert captured["fallbacks"] == "default" and captured["output_config"] == {"effort": "high"}
    assert [b["type"] for b in resp.blocks] == ["provider_opaque", "text", "tool_call"]
    api = p._to_api([ChatMessage("assistant", resp.blocks)])
    assert api[0]["content"][0] == {"type": "thinking", "thinking": "", "signature": "sig"}
    assert api[0]["content"][2]["type"] == "tool_use"
