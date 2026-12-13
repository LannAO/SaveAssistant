"""Web preview (Vercel): the full app on a throw-away database, loaded with
the real FM27 exports kept in tests/fixtures/real/.

The serverless filesystem is temporary, so each new instance starts again
from those exports; changes made in the preview can disappear. The preview
exists to look at and try the interface before a desktop version is cut.
"""

from __future__ import annotations

import os
from datetime import date
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
REAL = BACKEND / "tests" / "fixtures" / "real"
# (file stem, scope) imported into the preview save, in this order
EXPORTS = [("fm27_pt_plantel_equipa_principal", "own_squad"),
           ("fm27_pt_recrutamento_base_de_dados", "scouting")]
GAME_DATE = date(2026, 7, 1)  # entered by hand at import, as the user would


def configure() -> None:
    db = Path(os.environ.get("TMPDIR", "/tmp")) / "save_assistant_preview.db"
    os.environ.setdefault("SAVE_ASSISTANT_DATABASE_URL", f"sqlite:///{db.as_posix()}")
    os.environ.setdefault("SAVE_ASSISTANT_BACKEND_DIR", str(BACKEND))
    os.environ.setdefault("SAVE_ASSISTANT_PREVIEW", "1")


def seed(app) -> None:
    """Create the preview save from the real exports, once per database."""
    from save_assistant.ingestion import service
    from save_assistant.memory import monitor
    from save_assistant.persistence.models import Save

    settings = app.state.settings
    with app.state.session_factory() as session:
        if session.query(Save).count():
            return
        save = Save(name="Prévia — dados reais", club_name="Vasco da Gama")
        session.add(save)
        session.flush()
        for stem, scope in EXPORTS:
            path = REAL / f"{stem}.csv"
            if not path.exists():
                continue
            content = path.read_bytes()
            batch, _ = service.receive(session, save.id, filename=path.name, content=content, scope=scope,
                                       max_bytes=len(content) + 1, game_date=GAME_DATE)
            service.apply(session, save.id, batch.id)
        monitor.run_after_change(session, save.id, settings.analytics, True, trigger="preview")
        session.commit()


def create_preview_app():
    configure()
    from save_assistant.api.app import create_app

    app = create_app()
    seed(app)
    return app
