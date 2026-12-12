"""Private channel between the desktop window and its embedded server.

The desktop app starts the server on a random loopback port and generates a
secret for that launch. The window opens ``/?desktop_token=<secret>`` once;
the server answers with a cookie and redirects to ``/``. From then on every
request (interface files and API) must carry that cookie, so other programs on
the machine, or web pages in a browser, cannot use the server.

Only enabled when ``SAVE_ASSISTANT_DESKTOP_TOKEN`` is set (the desktop
launcher sets it); the normal ``serve`` command is unaffected.
"""

from __future__ import annotations

import hmac
from http.cookies import SimpleCookie
from urllib.parse import parse_qs

COOKIE = "sa_desktop"


class DesktopTokenMiddleware:
    def __init__(self, app, token: str):
        self.app = app
        self.token = token

    def _ok(self, value: str | None) -> bool:
        return bool(value) and hmac.compare_digest(value, self.token)

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        headers = dict(scope.get("headers") or [])
        cookie = SimpleCookie()
        try:
            cookie.load(headers.get(b"cookie", b"").decode("latin-1"))
        except Exception:  # malformed cookie header: treat as absent
            cookie = SimpleCookie()
        if COOKIE in cookie and self._ok(cookie[COOKIE].value):
            return await self.app(scope, receive, send)

        query = parse_qs(scope.get("query_string", b"").decode())
        if scope["path"] == "/" and self._ok((query.get("desktop_token") or [None])[0]):
            await send({"type": "http.response.start", "status": 303, "headers": [
                (b"location", b"/"),
                (b"set-cookie", f"{COOKIE}={self.token}; Path=/; HttpOnly; SameSite=Strict".encode()),
                (b"cache-control", b"no-store"),
            ]})
            return await send({"type": "http.response.body", "body": b""})

        body = b'{"error":{"code":"forbidden","message":"Desktop session required","details":{}}}'
        await send({"type": "http.response.start", "status": 403,
                    "headers": [(b"content-type", b"application/json")]})
        await send({"type": "http.response.body", "body": body})
