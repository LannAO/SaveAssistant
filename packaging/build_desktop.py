"""Build the desktop executable with PyInstaller.

Run from the repository root after `npm run build` in frontend/:

    pip install "./backend[anthropic,desktop]" pyinstaller
    python packaging/build_desktop.py

Produces a windowed application (no console) holding Python, the backend,
the migrations and the built interface: dist/SaveAssistant.exe on Windows
(one file), dist/SaveAssistant.app on macOS. It must be built on the platform it
is for (Windows on Windows, macOS on macOS); the GitHub workflow
.github/workflows/desktop.yml does that.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import PyInstaller.__main__

ROOT = Path(__file__).resolve().parents[1]
SEP = os.pathsep


def data(src: Path, dest: str) -> str:
    return f"--add-data={src}{SEP}{dest}"


def main() -> None:
    dist = ROOT / "frontend" / "dist"
    if not (dist / "index.html").exists():
        sys.exit("frontend/dist is missing: run `npm run build` in frontend/ first")
    if sys.platform == "darwin":
        layout = ["--onedir", "--osx-bundle-identifier=io.github.lannao.saveassistant",
                  "--hidden-import=webview.platforms.cocoa"]
    elif sys.platform == "win32":
        layout = ["--onefile", "--hidden-import=webview.platforms.edgechromium",
                  "--hidden-import=webview.platforms.winforms", "--hidden-import=clr"]
    else:
        layout = ["--onefile"]
    PyInstaller.__main__.run([
        str(ROOT / "packaging" / "launcher.py"),
        "--name=SaveAssistant",
        "--windowed",
        "--noconfirm",
        *layout,
        f"--distpath={ROOT / 'dist'}",
        f"--workpath={ROOT / 'build' / 'pyinstaller'}",
        f"--specpath={ROOT / 'build'}",
        data(dist, "frontend/dist"),
        data(ROOT / "backend" / "alembic.ini", "backend"),
        data(ROOT / "backend" / "migrations", "backend/migrations"),
        data(ROOT / "backend" / "save_assistant" / "ingestion" / "builtin_mappings",
             "save_assistant/ingestion/builtin_mappings"),
        f"--paths={ROOT / 'backend'}",
        "--collect-submodules=save_assistant",
        "--collect-submodules=uvicorn",
        "--collect-submodules=alembic",
        "--collect-data=alembic",
        "--hidden-import=anthropic",
        "--collect-data=webview",
        "--exclude-module=pytest",
    ])


if __name__ == "__main__":
    main()
