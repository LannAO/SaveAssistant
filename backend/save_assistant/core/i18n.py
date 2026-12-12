"""Language of user-facing messages.

Messages are written in English as templates (``tr("Save {id} not found",
id=...)``); a Portuguese catalogue (``i18n_pt.PT``) gives the translation of
each template. The language comes from the request's ``X-Language`` header
(``pt`` or ``en``) and defaults to English for API clients that send none.

Texts stored in the database (import issues, monitoring priorities) are
written in the language of the request that created them.
"""

from __future__ import annotations

from contextvars import ContextVar

from save_assistant.core.i18n_pt import PT

LANGUAGES = ("pt", "en")
_lang: ContextVar[str] = ContextVar("lang", default="en")


def set_language(lang: str | None):
    return _lang.set(lang if lang in LANGUAGES else "en")


def reset_language(token) -> None:
    _lang.reset(token)


def current_language() -> str:
    return _lang.get()


def tr(template: str, **params) -> str:
    text = PT.get(template, template) if _lang.get() == "pt" else template
    return text.format(**params) if params else text
