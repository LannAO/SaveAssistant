import tomllib
from pathlib import Path

from save_assistant import __version__, updater


def _release(tag, assets=("SaveAssistant-Windows.exe", "SaveAssistant-macOS.zip"), body="- novidade"):
    return {"tag_name": tag, "body": body, "html_url": f"https://github.com/x/releases/tag/{tag}",
            "assets": [{"name": n, "browser_download_url": f"https://dl/{n}"} for n in assets]}


def test_version_is_single_sourced():
    py = tomllib.loads((Path(__file__).parents[1] / "pyproject.toml").read_text())
    assert py["project"]["version"] == __version__
    assert updater.parse_version(__version__) is not None


def test_version_comparison_is_numeric():
    assert updater.is_newer("v0.10.0", "0.9.9")
    assert updater.is_newer("v1.0.0", "0.99.0")
    assert not updater.is_newer("v0.2.0", "0.2.0")
    assert not updater.is_newer("desktop-latest", "0.1.0")  # unversioned tag never counts


def test_check_reports_newer_release_and_asset_for_the_platform():
    r = updater.check("0.2.0", platform="win32", fetch=lambda: _release("v0.3.0"))
    assert r["available"] and r["latest"] == "0.3.0" and r["notes"] == "- novidade"
    assert r["asset_url"] == "https://dl/SaveAssistant-Windows.exe"
    assert r["can_install"] is False  # tests do not run from a packaged executable
    mac = updater.check("0.2.0", platform="darwin", fetch=lambda: _release("v0.3.0"))
    assert mac["asset_url"] == "https://dl/SaveAssistant-macOS.zip"


def test_check_same_version_or_missing_asset():
    assert not updater.check("0.3.0", platform="win32", fetch=lambda: _release("v0.3.0"))["available"]
    r = updater.check("0.2.0", platform="win32", fetch=lambda: _release("v0.3.0", assets=()))
    assert r["available"] and r["asset_url"] is None and not r["can_install"]


def test_offline_is_reported_not_raised():
    def boom():
        raise OSError("no network")
    r = updater.check("0.2.0", fetch=boom)
    assert r["available"] is False and "no network" in r["error"]


def test_can_install_only_when_frozen(monkeypatch):
    assert not updater.can_install("win32")
    monkeypatch.setattr("sys.frozen", True, raising=False)
    assert updater.can_install("win32") and updater.can_install("darwin")
    assert not updater.can_install("linux")


def test_windows_script_waits_swaps_and_restarts():
    s = updater.windows_script(Path(r"C:\A\SaveAssistant.exe.new"), Path(r"C:\A\SaveAssistant.exe"), [11, 22])
    assert 'tasklist /FI "PID eq 11"' in s and 'tasklist /FI "PID eq 22"' in s
    assert r'move /Y "C:\A\SaveAssistant.exe.new" "C:\A\SaveAssistant.exe"' in s
    assert s.index("move /Y") < s.index('start "" "C:\\A\\SaveAssistant.exe"')


def test_macos_script_keeps_the_old_app_if_the_swap_fails():
    s = updater.macos_script(Path("/tmp/u/SaveAssistant.app"), Path("/Applications/SaveAssistant.app"), 42)
    assert "kill -0 42" in s
    assert 'mv "/Applications/SaveAssistant.app" "/Applications/SaveAssistant.app.old"' in s
    assert 'else [ -d "/Applications/SaveAssistant.app" ] || mv' in s
    assert s.rstrip().endswith('rm -f "$0"') and 'open "/Applications/SaveAssistant.app"' in s


def test_changelog_has_notes_for_this_version():
    text = (Path(__file__).parents[2] / "CHANGELOG.md").read_text(encoding="utf-8")
    assert f"## [{__version__}]" in text
