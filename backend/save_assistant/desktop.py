"""Desktop launcher: start the server and open the interface in the browser.

Used by the packaged executable (see packaging/), so a user can run Save
Assistant with a double click, without installing Python or Node. Data lives
in the user's application-data folder, not next to the executable, so it
survives downloading a newer version.

    python -m save_assistant.desktop [--port 8000] [--no-browser] [--smoke]

``--smoke`` starts the server on a free port, checks the API and the
interface answer, and exits; the build pipeline runs it on every platform.
"""

from __future__ import annotations

import argparse
import json
import os
import socket
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

APP = "SaveAssistant"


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


def _get(url: str, timeout: float = 2.0) -> tuple[int, bytes]:
    with urllib.request.urlopen(url, timeout=timeout) as r:  # noqa: S310 - local URL only
        return r.status, r.read()


def already_running(port: int) -> bool:
    try:
        status, body = _get(f"http://127.0.0.1:{port}/api/health", 1.0)
        return status == 200 and json.loads(body).get("status") == "ok"
    except Exception:
        return False


def port_free(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex(("127.0.0.1", port)) != 0


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def wait_ready(port: int, seconds: float = 60) -> bool:
    end = time.time() + seconds
    while time.time() < end:
        if already_running(port):
            return True
        time.sleep(0.3)
    return False


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="SaveAssistant")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--smoke", action="store_true", help="start, check, exit (for builds)")
    args = parser.parse_args(argv)

    db = configure_environment()
    port = free_port() if args.smoke else args.port
    url = f"http://127.0.0.1:{port}/"

    if not args.smoke and already_running(port):
        print(f"Save Assistant já está aberto em {url}")
        webbrowser.open(url)
        return 0
    if not args.smoke and not port_free(port):
        port = free_port()
        url = f"http://127.0.0.1:{port}/"

    import uvicorn

    from save_assistant.api.app import create_app

    if not (Path(os.environ["SAVE_ASSISTANT_FRONTEND_DIST"]) / "index.html").exists():
        print("Interface não encontrada no pacote:", os.environ["SAVE_ASSISTANT_FRONTEND_DIST"])
        return 2

    server = uvicorn.Server(uvicorn.Config(create_app(), host="127.0.0.1", port=port, log_level="warning"))

    if args.smoke:
        t = threading.Thread(target=server.run, daemon=True)
        t.start()
        ok = wait_ready(port)
        page = _get(url)[1].decode("utf-8", "replace") if ok else ""
        server.should_exit = True
        t.join(10)
        if ok and "<div id=\"root\">" in page:
            print("smoke ok:", url, "database:", db)
            return 0
        print("smoke failed")
        return 1

    def open_when_ready() -> None:
        if wait_ready(port) and not args.no_browser:
            webbrowser.open(url)

    threading.Thread(target=open_when_ready, daemon=True).start()
    print("Save Assistant está rodando em", url, flush=True)
    print("Seus dados ficam em:", db, flush=True)
    print("Para encerrar, feche esta janela.", flush=True)
    server.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
