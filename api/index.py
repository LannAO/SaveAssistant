"""Vercel entry point for the web preview (see backend/save_assistant/preview.py)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from save_assistant.preview import create_preview_app  # noqa: E402

app = create_preview_app()
