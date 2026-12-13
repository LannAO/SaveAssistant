"""Desktop application: Save Assistant in its own window.

The packaged executable (see packaging/) runs this module. It starts the
server on a loopback port that only this window can use (a secret generated
at each launch, see api/desktop_token.py) and shows the interface in a native
window (WebView2 on Windows, WebKit on macOS) through pywebview. No browser
and no console window are involved.

The window exposes ``window.pywebview.api`` to the interface (see
``Bridge``): native dialogs and, later, access to folders the user chooses on
their computer.

Data lives in the user's application-data folder, not next to the
executable, so a newer download keeps it.

    python -m save_assistant.desktop            # open the window
    python -m save_assistant.desktop --browser  # same server, system browser
    python -m save_assistant.desktop --smoke    # server checks, no window
    python -m save_assistant.desktop --smoke-window  # open, check, close
"""

from __future__ import annotations

import argparse
import json
import os
import secrets
import socket
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

from save_assistant import __version__

APP = "SaveAssistant"
TITLE = "Save Assistant"
VERSION = __version__
# A fixed port keeps the interface's origin stable between launches, so its
# saved preferences (language, last save) persist. Another free port is used
# when it is taken.
PREFERRED_PORT = 51735


def bundle_dir() -> Path:
    """Folder holding bundled resources (PyInstaller unpacks them to _MEIPASS)."""
    frozen = getattr(sys, "_MEIPASS", None)
    if frozen:
        return Path(frozen)
    return Path(__file__).resolve().parents[2]  # repository root in a checkout


def data_dir() -> Path:
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")
    d = base / APP
    d.mkdir(parents=True, exist_ok=True)
    return d


def configure_environment() -> Path:
    root = bundle_dir()
    os.environ.setdefault("SAVE_ASSISTANT_BACKEND_DIR", str(root / "backend"))
    os.environ.setdefault("SAVE_ASSISTANT_FRONTEND_DIST", str(root / "frontend" / "dist"))
    db = data_dir() / "save_assistant.db"
    os.environ.setdefault("SAVE_ASSISTANT_DATABASE_URL", f"sqlite:///{db.as_posix()}")
    return db


def redirect_output_if_windowed() -> Path:
    """A windowed executable has no console: keep output in a log file."""
    log = data_dir() / "save_assistant.log"
    if sys.stdout is None or sys.stderr is None:
        stream = open(log, "a", encoding="utf-8", buffering=1)  # noqa: SIM115 - lives as long as the app
        sys.stdout = sys.stdout or stream
        sys.stderr = sys.stderr or stream
    return log


def port_free(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex(("127.0.0.1", port)) != 0


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def request(url: str, token: str | None = None, timeout: float = 2.0) -> tuple[int, bytes]:
    req = urllib.request.Request(url)
    if token:
        req.add_header("Cookie", f"sa_desktop={token}")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:  # noqa: S310 - loopback only
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def wait_ready(port: int, token: str, seconds: float = 60) -> bool:
    end = time.time() + seconds
    while time.time() < end:
        try:
            status, body = request(f"http://127.0.0.1:{port}/api/health", token, 1.0)
            if status == 200 and json.loads(body).get("status") == "ok":
                return True
        except Exception:
            pass
        time.sleep(0.2)
    return False


def start_server(port: int, token: str):
    os.environ["SAVE_ASSISTANT_DESKTOP_TOKEN"] = token
    import uvicorn

    from save_assistant.api.app import create_app

    config = uvicorn.Config(create_app(), host="127.0.0.1", port=port, log_level="warning",
                            log_config=None, access_log=False)
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True, name="save-assistant-server")
    thread.start()
    return server, thread


class Bridge:
    """Functions the interface can call as ``window.pywebview.api.<name>()``.

    Attributes starting with an underscore are not exposed to the page.
    """

    def __init__(self, db: Path):
        self._db = db
        self._window = None

    def app_info(self) -> dict:
        return {"app": TITLE, "version": VERSION, "desktop": True,
                "data_folder": str(self._db.parent), "platform": sys.platform}

    def check_update(self) -> dict:
        """Latest published version vs this one (see updater.py)."""
        from save_assistant import updater

        return updater.check()

    def install_update(self, asset_url: str) -> dict:
        """Download the new version, hand over to the swap script and close."""
        from save_assistant import updater

        try:
            updater.install(asset_url)
        except Exception as exc:
            return {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
        if self._window is not None:
            threading.Timer(0.5, self._window.destroy).start()
        return {"ok": True}

    def open_url(self, url: str) -> bool:
        """Open a web page in the system browser (release notes, downloads)."""
        if not url.startswith("https://github.com/"):
            return False
        import webbrowser

        return webbrowser.open(url)

    def choose_folder(self, start: str = "") -> str | None:
        """Native folder picker; returns the chosen path or None."""
        if self._window is None:
            return None
        import webview

        result = self._window.create_file_dialog(webview.FileDialog.FOLDER, directory=start or "")
        return result[0] if result else None


def _check_window(window, outcome: dict) -> None:
    """--smoke-window: wait for the interface to render, then close."""
    end = time.time() + 60
    while time.time() < end:
        try:
            h1 = window.evaluate_js("(document.querySelector('h1') || {}).textContent || ''")
            api = window.evaluate_js(
                "!!(window.pywebview && window.pywebview.api && window.pywebview.api.choose_folder)")
            if h1 and api:
                outcome.update(ok=True, h1=h1)
                break
        except Exception as exc:  # the page may still be loading
            outcome["last_error"] = repr(exc)
        time.sleep(0.5)
    window.destroy()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog=APP)
    parser.add_argument("--browser", action="store_true", help="use the system browser instead of a window")
    parser.add_argument("--smoke", action="store_true", help="check the server without a window, then exit")
    parser.add_argument("--smoke-window", action="store_true", help="open the window, check it, then exit")
    args = parser.parse_args(argv)

    log = redirect_output_if_windowed()
    db = configure_environment()
    if not (Path(os.environ["SAVE_ASSISTANT_FRONTEND_DIST"]) / "index.html").exists():
        print("Interface not found in the package:", os.environ["SAVE_ASSISTANT_FRONTEND_DIST"])
        return 2

    token = secrets.token_urlsafe(32)
    port = PREFERRED_PORT if not args.smoke and port_free(PREFERRED_PORT) else free_port()
    base = f"http://127.0.0.1:{port}"
    server, thread = start_server(port, token)
    if not wait_ready(port, token):
        print("The server did not start; see", log)
        return 1
    entry = f"{base}/?desktop_token={token}"

    if args.smoke:
        denied = request(f"{base}/api/saves")[0]
        allowed = request(f"{base}/api/saves", token)[0]
        page = request(f"{base}/", token)[1].decode("utf-8", "replace")
        # the mappings shipped inside the executable must be installed
        mappings = request(f"{base}/api/mappings", token)[1].decode("utf-8", "replace")
        builtin = "fm27-pt-plantel-equipa-principal" in mappings
        server.should_exit = True
        thread.join(10)
        ok = denied == 403 and allowed == 200 and '<div id="root">' in page and builtin
        print("smoke", "ok" if ok else "failed",
              {"without_token": denied, "with_token": allowed, "builtin_mappings": builtin}, "database:", db)
        return 0 if ok else 1

    if args.browser:
        import webbrowser

        webbrowser.open(entry)
        print("Save Assistant:", base, "- close this window to stop.", flush=True)
        try:
            thread.join()
        except KeyboardInterrupt:
            server.should_exit = True
        return 0

    import webview

    bridge = Bridge(db)
    window = webview.create_window(TITLE, entry, js_api=bridge, width=1400, height=900,
                                   min_size=(1000, 650), text_select=True)
    bridge._window = window
    outcome: dict = {"ok": False}
    if args.smoke_window:  # never hang a build if the window cannot open
        def watchdog() -> None:
            time.sleep(120)
            print("smoke-window timed out", outcome, flush=True)
            os._exit(3)

        threading.Thread(target=watchdog, daemon=True).start()
    webview.start(
        _check_window if args.smoke_window else None,
        (window, outcome) if args.smoke_window else None,
        private_mode=False,
        storage_path=str(data_dir() / "webview"),
    )
    server.should_exit = True
    thread.join(10)
    if args.smoke_window:
        print("smoke-window", outcome, flush=True)
        return 0 if outcome.get("ok") else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
