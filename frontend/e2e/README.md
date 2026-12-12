# End-to-end tests

`npm run e2e` builds the frontend, starts the real backend on port 8765 with a
fresh temporary SQLite database, and drives every page in Chromium.

The fixtures are **abstract tokens** (`tok-1`, `h_m`…), not imitation Football
Manager data (ADR-0003). The backend must be installed (`pip install -e
"backend[dev]"`); set `PYTHON` if `python` is not the right interpreter and
`PW_CHROMIUM_PATH` to use an already-installed Chromium.
