# Save Assistant

An AI Sporting Director for Football Manager 27: it turns real exports from a
save into persistent, traceable sporting intelligence. It advises; the user
decides and acts in the game. It never acts in the game.

## Status

Backend, frontend, analytics, memory and the runtime assistant are implemented
and tested. **No real FM27 export has been processed yet.** The first real
`.csv` needs a mapping (see `docs/data/csv-import.md`). Known limitations:
`docs/known-limitations.md`.

## Desktop version (no installation)

Save Assistant runs as a desktop application with its own window: no browser,
no console window. Download the file for your system from the repository's
**Releases** page, release "desktop-latest": `SaveAssistant-Windows.exe`, or
`SaveAssistant-macOS.zip` (unzip it, then open the Save Assistant app).

- Your data is kept in `%LOCALAPPDATA%\SaveAssistant` (Windows) or
  `~/Library/Application Support/SaveAssistant` (macOS), so a newer download
  keeps it. The sidebar shows the folder.
- The files are not code-signed. Windows may show "Windows protected your PC":
  click "More info", then "Run anyway". On macOS, right-click the app, choose
  "Open", then confirm.
- Windows uses the Edge WebView2 runtime, which Windows 10 and 11 already have.

How it works: `save_assistant.desktop` starts the server on a loopback port
and shows the interface in a native window (pywebview). Each launch generates
a secret that only the window knows; without it the server refuses every
request (`api/desktop_token.py`), so other programs and browser pages cannot
use it. The window exposes native functions to the interface
(`window.pywebview.api`, see `Bridge` in `desktop.py` and
`frontend/src/desktop.ts`), starting with a folder picker; this is where access
to the user's folders will be added. `.github/workflows/desktop.yml` builds
the applications with PyInstaller (`packaging/build_desktop.py`) on every
push, opens the real window on Windows and macOS to check it, and publishes
them on main.

## Run it

Requires Python 3.12+ and Node 20+.

```bash
pip install -e "backend[anthropic,dev]"
```

```bash
cd frontend && npm install && npm run build
```

```bash
cd backend && python -m save_assistant.cli serve
```

Open http://127.0.0.1:8000. The backend serves the built frontend and the API
under `/api`. For frontend development run `npm run dev` in `frontend/`
(proxies `/api` to port 8000).

Inspect a real export before writing its mapping:

```bash
cd backend && python -m save_assistant.cli profile path/to/export.csv --out profile.md
```

### Language

The interface is in Brazilian Portuguese by default; English is selectable in
the sidebar ("Idioma") and on the saves screen. The choice is kept in the
browser. The frontend sends it to the API as the `X-Language` header (`pt` or
`en`; API clients that send none get English), so server messages, import
issues and monitoring priorities come back in the same language. Texts stored
in the database keep the language of the request that created them. Source
strings are English; translations live in `frontend/src/i18n-pt.ts` and
`backend/save_assistant/core/i18n_pt.py`, and tests fail if a string is used
without a translation.

### Runtime assistant (optional)

Set `SAVE_ASSISTANT_AI_PROVIDER=anthropic` and authenticate with
`ant auth login` (or set `ANTHROPIC_API_KEY`). Without it, every other feature
works and the assistant page reports that it is not configured. Other settings:
`SAVE_ASSISTANT_DATABASE_URL`, `SAVE_ASSISTANT_AI_MODEL`,
`SAVE_ASSISTANT_AI_EFFORT`, `SAVE_ASSISTANT_CORS_ORIGINS`,
`SAVE_ASSISTANT_AUTO_MONITOR` (`0` disables automatic monitoring)
(see `backend/save_assistant/core/config.py`).

## Tests

See `docs/testing.md`. In short: `pytest` in `backend/`, `npm test` and
`npm run e2e` in `frontend/`; CI runs all of them. Real exports placed in `backend/tests/fixtures/real/`
(with a `.mapping.json` beside each) are exercised automatically.

## Documentation

- `docs/reports/` — implementation report (Portuguese)
- `docs/architecture/overview.md`, `docs/architecture/api.md`
- `docs/data/` — data requirements and the CSV import guide
- `docs/methodology/metrics.md` — every calculation and its caveats
- `docs/ai/runtime-assistant.md`, `docs/memory/decision-and-memory-model.md`
- `docs/adr/` — architecture decision records
- `docs/known-limitations.md`, `docs/plan/implementation-plan.md`

## Ground rules

No fictitious game data is ever created: parsers and content tests are built
only from the user's real exports (ADR-0003). Missing values are never zero.
