"""Every message template used with tr() has a Portuguese translation with the
same placeholders, and the X-Language header selects the language."""

import ast
import string
from pathlib import Path

from save_assistant.core.i18n import set_language, tr
from save_assistant.core.i18n_pt import PT

SRC = Path(__file__).resolve().parents[1] / "save_assistant"


def _templates():
    for path in SRC.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text())):
            if (isinstance(node, ast.Call) and getattr(node.func, "id", None) == "tr" and node.args
                    and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str)):
                yield path.name, node.args[0].value


def _fields(t):
    return {f for _, f, _, _ in string.Formatter().parse(t) if f}


def test_every_template_is_translated_with_same_placeholders():
    found = list(_templates())
    assert len(found) > 100
    missing = sorted({t for _, t in found if t not in PT})
    assert missing == []
    for _, t in found:
        assert _fields(PT[t]) == _fields(t), t


def test_tr_follows_language():
    token = set_language("pt")
    try:
        assert tr("Save {id} not found", id="x") == "Save x não encontrado"
    finally:
        token.var.reset(token)
    assert tr("Save {id} not found", id="x") == "Save x not found"


def test_header_selects_language(client):
    r = client.get("/api/saves/nope", headers={"X-Language": "pt"})
    assert r.status_code == 404 and r.json()["error"]["message"] == "Save nope não encontrado"
    assert client.get("/api/saves/nope").json()["error"]["message"] == "Save nope not found"
