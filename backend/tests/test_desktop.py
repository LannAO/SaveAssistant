"""The desktop launcher keeps data in the user's folder and finds bundled files."""

import os

from save_assistant import desktop


def test_configure_environment_uses_user_data_folder(tmp_path, monkeypatch):
    for k in ("SAVE_ASSISTANT_DATABASE_URL", "SAVE_ASSISTANT_FRONTEND_DIST", "SAVE_ASSISTANT_BACKEND_DIR"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr(desktop, "data_dir", lambda: tmp_path)
    db = desktop.configure_environment()
    assert db == tmp_path / "save_assistant.db"
    assert os.environ["SAVE_ASSISTANT_DATABASE_URL"].endswith("/save_assistant.db")
    assert os.environ["SAVE_ASSISTANT_BACKEND_DIR"].endswith("backend")
    assert os.environ["SAVE_ASSISTANT_FRONTEND_DIST"].replace("\\", "/").endswith("frontend/dist")


def test_existing_settings_are_respected(tmp_path, monkeypatch):
    monkeypatch.setenv("SAVE_ASSISTANT_DATABASE_URL", "sqlite:///custom.db")
    monkeypatch.setattr(desktop, "data_dir", lambda: tmp_path)
    desktop.configure_environment()
    assert os.environ["SAVE_ASSISTANT_DATABASE_URL"] == "sqlite:///custom.db"


def test_free_port_is_usable():
    assert desktop.port_free(desktop.free_port())


def _client(tmp_path, monkeypatch, token="secret-token"):
    from fastapi.testclient import TestClient

    from save_assistant.api.app import create_app
    from save_assistant.core.config import Settings

    monkeypatch.setenv("SAVE_ASSISTANT_DESKTOP_TOKEN", token)
    return TestClient(create_app(Settings(database_url=f"sqlite:///{tmp_path / 'd.db'}")))


def test_desktop_server_refuses_requests_without_the_window_secret(tmp_path, monkeypatch):
    c = _client(tmp_path, monkeypatch)
    assert c.get("/api/saves").status_code == 403
    assert c.get("/api/health").status_code == 403
    assert c.get("/?desktop_token=wrong", follow_redirects=False).status_code == 403
    c.cookies.set("sa_desktop", "wrong")
    assert c.get("/api/saves").status_code == 403


def test_window_secret_sets_cookie_then_api_works(tmp_path, monkeypatch):
    c = _client(tmp_path, monkeypatch)
    r = c.get("/?desktop_token=secret-token", follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/"
    assert "HttpOnly" in r.headers["set-cookie"] and "SameSite=Strict" in r.headers["set-cookie"]
    assert c.get("/api/saves").status_code == 200


def test_normal_server_has_no_desktop_check(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    from save_assistant.api.app import create_app
    from save_assistant.core.config import Settings

    monkeypatch.delenv("SAVE_ASSISTANT_DESKTOP_TOKEN", raising=False)
    c = TestClient(create_app(Settings(database_url=f"sqlite:///{tmp_path / 'n.db'}")))
    assert c.get("/api/saves").status_code == 200


def test_bridge_reports_data_folder(tmp_path):
    b = desktop.Bridge(tmp_path / "save_assistant.db")
    info = b.app_info()
    assert info["desktop"] is True and info["data_folder"] == str(tmp_path)
    assert b.choose_folder() is None  # no window yet
