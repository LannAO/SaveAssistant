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
