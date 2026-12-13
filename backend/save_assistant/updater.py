"""Self-update for the desktop executable.

Releases are published on GitHub with a version tag (``v0.2.0``) only when a
version is cut (see .github/workflows/desktop.yml and CHANGELOG.md). At launch
the app asks GitHub for the latest release; when it is newer, the interface
offers to install it. Installing downloads the asset for this system next to
the running app, then a small script waits for the app to close, swaps the
files and starts the new version. The database lives in the user's data
folder (see desktop.data_dir), so saves are kept.

Network failures never break the app: ``check`` reports them and the
interface stays quiet.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from collections.abc import Callable
from pathlib import Path

from save_assistant import __version__

REPO = "LannAO/SaveAssistant"
LATEST_API = f"https://api.github.com/repos/{REPO}/releases/latest"
RELEASES_PAGE = f"https://github.com/{REPO}/releases/latest"
USER_AGENT = "SaveAssistant-updater"
ASSETS = {"win32": "SaveAssistant-Windows.exe", "darwin": "SaveAssistant-macOS.zip"}

_VERSION_RE = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)$")


def parse_version(text: str) -> tuple[int, int, int] | None:
    m = _VERSION_RE.match((text or "").strip())
    return (int(m[1]), int(m[2]), int(m[3])) if m else None


def is_newer(candidate: str, current: str) -> bool:
    c, cur = parse_version(candidate), parse_version(current)
    return bool(c and cur and c > cur)


def asset_name(platform: str = sys.platform) -> str | None:
    return ASSETS.get(platform)


def fetch_latest(timeout: float = 6.0) -> dict:
    req = urllib.request.Request(LATEST_API, headers={
        "Accept": "application/vnd.github+json", "User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as r:  # noqa: S310 - fixed https URL
        return json.loads(r.read())


def can_install(platform: str = sys.platform) -> bool:
    """Only a packaged executable can replace itself."""
    return bool(getattr(sys, "frozen", False)) and platform in ASSETS


def check(current: str = __version__, *, platform: str = sys.platform,
          fetch: Callable[[], dict] = fetch_latest) -> dict:
    """Compare the running version with the latest published release."""
    out = {"current": current, "available": False, "latest": None, "notes": "",
           "page": RELEASES_PAGE, "asset_url": None, "can_install": False, "error": None}
    try:
        release = fetch()
    except Exception as exc:  # offline, rate-limited, repository not reachable...
        out["error"] = f"{type(exc).__name__}: {exc}"
        return out
    tag = release.get("tag_name") or ""
    if parse_version(tag) is None:  # e.g. an old unversioned release
        return out
    out["latest"] = tag.lstrip("v")
    out["notes"] = release.get("body") or ""
    out["page"] = release.get("html_url") or RELEASES_PAGE
    name = asset_name(platform)
    url = next((a.get("browser_download_url") for a in release.get("assets") or []
                if a.get("name") == name), None)
    out["asset_url"] = url
    out["available"] = is_newer(tag, current)
    out["can_install"] = out["available"] and bool(url) and can_install(platform)
    return out


def download(url: str, dest: Path, timeout: float = 60.0) -> Path:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    tmp = dest.with_name(dest.name + ".part")
    with urllib.request.urlopen(req, timeout=timeout) as r, open(tmp, "wb") as f:  # noqa: S310
        shutil.copyfileobj(r, f, 1024 * 256)
    tmp.replace(dest)
    return dest


# ------------------------------------------------------------ swap scripts


def windows_script(new_exe: Path, current_exe: Path, pids: list[int]) -> str:
    """cmd script: wait for every given process to end, replace, restart."""
    waits = "\n".join(
        f':wait{p}\ntasklist /FI "PID eq {p}" 2>nul | find "{p}" >nul && '
        f"(timeout /t 1 /nobreak >nul & goto wait{p})" for p in pids)
    return (
        "@echo off\r\n" + waits.replace("\n", "\r\n") + "\r\n"
        "set tries=0\r\n"
        ":swap\r\n"
        f'move /Y "{new_exe}" "{current_exe}" >nul 2>&1\r\n'
        "if errorlevel 1 (\r\n"
        "  set /a tries+=1\r\n"
        "  if %tries% lss 30 (timeout /t 1 /nobreak >nul & goto swap)\r\n"
        ")\r\n"
        f'start "" "{current_exe}"\r\n'
        '(goto) 2>nul & del "%~f0"\r\n'
    )


def macos_script(new_app: Path, current_app: Path, pid: int) -> str:
    old = current_app.with_name(current_app.name + ".old")
    return (
        "#!/bin/sh\n"
        f"while kill -0 {pid} 2>/dev/null; do sleep 1; done\n"
        f'rm -rf "{old}"\n'
        f'if mv "{current_app}" "{old}" && mv "{new_app}" "{current_app}"; then rm -rf "{old}"; '
        f'else [ -d "{current_app}" ] || mv "{old}" "{current_app}"; fi\n'
        f'xattr -dr com.apple.quarantine "{current_app}" 2>/dev/null\n'
        f'open "{current_app}"\n'
        'rm -f "$0"\n'
    )


def install(asset_url: str, *, platform: str = sys.platform) -> None:
    """Download the new version and start the swap script. The caller must
    close the app right after this returns, so the script can proceed."""
    if not can_install(platform):
        raise RuntimeError("Only the packaged desktop app can update itself.")
    current_exe = Path(sys.executable).resolve()
    if platform == "win32":
        new_exe = download(asset_url, current_exe.with_name(current_exe.name + ".new"))
        # PyInstaller one-file: a bootloader parent process runs this one.
        pids = sorted({os.getpid(), os.getppid()})
        script = Path(tempfile.gettempdir()) / "SaveAssistant-update.cmd"
        script.write_text(windows_script(new_exe, current_exe, pids), encoding="mbcs")
        flags = 0x00000008 | 0x00000200 | 0x08000000  # DETACHED | NEW_GROUP | NO_WINDOW
        subprocess.Popen(["cmd", "/c", str(script)], creationflags=flags, close_fds=True)  # noqa: S603,S607
    elif platform == "darwin":
        app = current_exe.parents[2]  # .../SaveAssistant.app/Contents/MacOS/SaveAssistant
        work = Path(tempfile.mkdtemp(prefix="SaveAssistant-update-"))
        archive = download(asset_url, work / "update.zip")
        subprocess.run(["/usr/bin/ditto", "-x", "-k", str(archive), str(work)], check=True)  # noqa: S603
        new_app = work / "SaveAssistant.app"
        if not new_app.is_dir():
            raise RuntimeError("The downloaded archive does not contain SaveAssistant.app")
        script = work / "swap.sh"
        script.write_text(macos_script(new_app, app, os.getpid()), encoding="utf-8")
        subprocess.Popen(["/bin/sh", str(script)], start_new_session=True, close_fds=True)  # noqa: S603
    else:  # pragma: no cover - guarded by can_install
        raise RuntimeError(f"Unsupported platform {platform}")
