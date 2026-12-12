from save_assistant.assistant.providers.base import ProviderResponse
from save_assistant.assistant.providers.scripted import ScriptedProvider
from tests.conftest import make_client
from tests.tokens import UID_MAPPING, row, table


def _upload(client, save_id, content, **form):
    return client.post(f"/api/saves/{save_id}/imports", files={"file": ("t.csv", content, "text/csv")},
                       data={"scope": "own_squad", **form})


def test_end_to_end_flow(client):
    assert client.get("/api/health").json()["assistant_configured"] is False
    save = client.post("/api/saves", json={"name": "s"}).json()
    m = client.post("/api/mappings", json=UID_MAPPING)
    assert m.status_code == 201
    up = _upload(client, save["id"], table([row(1), row(2, c="bad")]), game_date="2030-01-01")
    assert up.status_code == 201 and up.json()["status"] == "profiled"
    bid = up.json()["id"]
    assert up.json()["report"]["candidate_mappings"][0]["name"] == "token-uid"
    applied = client.post(f"/api/saves/{save['id']}/imports/{bid}/apply", json={})
    assert applied.json()["report"]["imported"] == 2
    issues = client.get(f"/api/saves/{save['id']}/imports/{bid}/issues").json()
    assert issues[0]["code"] == "not_a_number"
    squad = client.get(f"/api/saves/{save['id']}/squad").json()
    assert squad["summary"]["count"] == 2
    assert client.get(f"/api/saves/{save['id']}/performance", params={"group": "ST"}).status_code == 200
    doc = client.post(f"/api/saves/{save['id']}/documents/strategic_plan/default", json={"body": {}})
    assert doc.status_code == 201 and doc.json()["version"] == 1
    dec = client.post(f"/api/saves/{save['id']}/decisions", json={
        "title": "t", "category": "other", "origin": "independent", "human_decision": {"decision": "x"}})
    assert dec.status_code == 201 and dec.json()["stages_completed"] == ["human_decision"]
    assert client.post(f"/api/saves/{save['id']}/monitor/run").status_code == 200


def test_errors_are_explicit(client):
    r = client.get("/api/saves/nope")
    assert r.status_code == 404 and r.json()["error"]["code"] == "not_found"
    save = client.post("/api/saves", json={"name": "s"}).json()
    r = _upload(client, save["id"], b"")
    assert r.status_code == 422
    r = _upload(client, save["id"], b"\x00\x00binary")
    assert r.status_code == 415
    conv = client.post(f"/api/saves/{save['id']}/conversations", json={}).json()
    r = client.post(f"/api/saves/{save['id']}/conversations/{conv['id']}/messages", json={"text": "hi"})
    assert r.status_code == 503 and r.json()["error"]["code"] == "assistant_unavailable"


def test_chat_endpoint_with_injected_provider(db_url):
    provider = ScriptedProvider([ProviderResponse([{"type": "text", "text": "ok"}], "end_turn")])
    with make_client(db_url, provider) as client:
        save = client.post("/api/saves", json={"name": "s"}).json()
        conv = client.post(f"/api/saves/{save['id']}/conversations", json={}).json()
        r = client.post(f"/api/saves/{save['id']}/conversations/{conv['id']}/messages", json={"text": "hi"})
        assert r.status_code == 200 and r.json()["answer"] == "ok"
        msgs = client.get(f"/api/saves/{save['id']}/conversations/{conv['id']}").json()["messages"]
        assert len(msgs) == 2


def _setup_expiring(client):
    save = client.post("/api/saves", json={"name": "s"}).json()
    client.post("/api/mappings", json=UID_MAPPING)
    up = _upload(client, save["id"], table([row(1, end="2030-01-20"), row(2, end="2030-01-25")]),
                 game_date="2030-01-01")
    return save["id"], up.json()["id"]


def test_monitoring_runs_automatically_after_import_and_documents(client):
    sid, bid = _setup_expiring(client)
    applied = client.post(f"/api/saves/{sid}/imports/{bid}/apply", json={}).json()
    assert applied["monitor"]["trigger"] == f"import:{bid}"
    assert applied["monitor"]["created"] == 2
    keys = {p["dedupe_key"] for p in client.get(f"/api/saves/{sid}/priorities").json()}
    assert {"contract:" in k for k in keys} == {True}
    doc = client.post(f"/api/saves/{sid}/documents/squad_requirements/default",
                      json={"body": {"groups": {}}}).json()
    assert doc["monitor"]["created"] == 0 and doc["monitor"]["unchanged"] == 2
    other = client.post(f"/api/saves/{sid}/documents/sporting_identity/default", json={"body": {}}).json()
    assert "monitor" not in other


def test_automatic_monitoring_can_be_disabled(db_url):
    from fastapi.testclient import TestClient

    from save_assistant.api.app import create_app
    from save_assistant.core.config import Settings
    from tests.conftest import TEST_ANALYTICS

    with TestClient(create_app(Settings(database_url=db_url, analytics=TEST_ANALYTICS, auto_monitor=False))) as c:
        sid, bid = _setup_expiring(c)
        applied = c.post(f"/api/saves/{sid}/imports/{bid}/apply", json={}).json()
        assert applied["monitor"] is None
        assert c.get(f"/api/saves/{sid}/priorities").json() == []
