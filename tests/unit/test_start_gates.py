"""The start gates: a wrong-size game, a desktop that cannot size the window
and a Roblox setting that breaks the bot each stop or warn in plain words
(act/bootstrap.wrong_size, cli/doctor.desktop_check, platform/gameprefs.BREAKS,
vision/screen.report)."""
import os
import pathlib

import cv2
import numpy as np
import pytest

import hivemind
from hivemind.act import bootstrap, join
from hivemind.cli import doctor
from hivemind.platform import gameprefs
from hivemind.platform import session as session_mod
from hivemind.vision import screen
from hivemind.world import settings

REPO = pathlib.Path(hivemind.__file__).resolve().parents[2]
FIX = REPO / "tests/fixtures/screens"


def blank(w, h):
    return np.zeros((h, w, 3), np.uint8)


def test_only_a_1920x1080_picture_starts():
    assert bootstrap.wrong_size(blank(1920, 1080), False) == ""
    assert bootstrap.wrong_size(blank(1920, 1080), True, "roblox window: client 1920x1080") == ""
    linux = bootstrap.wrong_size(blank(1280, 720), False)
    assert "1280x720" in linux and "1920x1080" in linux and "KDE Plasma" in linux
    win = bootstrap.wrong_size(blank(1920, 1009), True)
    assert "1920x1009" in win and "monitor of at least 1920x1080" in win and "100%" in win
    # Windows: the client area stayed another size although the frame is right
    off = bootstrap.wrong_size(blank(1920, 1080), True, "client 1920x1009 -- NOT 1920x1080")
    assert off.startswith("the Roblox window did not stay at 1920x1080 (client 1920x1009")
    assert "is 1920x1080, but" not in off and "monitor of at least 1920x1080" in off
    assert bootstrap.wrong_size(blank(1920, 1080), False, "NOT") == ""    # Linux has no such line


def test_the_gate_and_the_no_kwin_line_are_wired():
    src = (REPO / "src/hivemind/act/bootstrap.py").read_text()
    assert src.index("wrong = ") < src.index('return finish(True, "in game")')
    assert "return finish(False, wrong)" in src and "NO_KWIN.format" in src
    assert '"app never reached home", THEME_HINT if state in (' in src
    assert "ss.Screen.LOADING, ss.Screen.UNKNOWN" in src
    # a possibility, in brackets, so run_farm's ": <cause>" still reads after it
    assert join.THEME_HINT.startswith(" (if ") and join.THEME_HINT.endswith(")")
    assert "the cause" not in join.THEME_HINT
    assert "Roblox setting that breaks the bot" in (REPO / "src/hivemind/watchdog.py").read_text()
    farm = (REPO / "scripts/run_farm.py").read_text()
    assert "line.startswith(gameprefs.BREAKS)" in farm and "screen_mod.report(" in farm
    assert "ANCHORS_LIVE = False" in (REPO / "src/hivemind/vision/screen.py").read_text()


def test_the_doctor_says_only_kde_plasma_is_supported(monkeypatch):
    monkeypatch.setattr(doctor, "which", lambda name: "/usr/bin/" + name)
    monkeypatch.setenv("XDG_CURRENT_DESKTOP", "GNOME")
    check = doctor.desktop_check()
    assert check.status == doctor.WARN and "only KDE Plasma (Wayland)" in check.fix
    monkeypatch.setenv("XDG_CURRENT_DESKTOP", "KDE")
    assert doctor.desktop_check().status == doctor.OK
    monkeypatch.setattr(doctor, "which", lambda name: None)
    assert doctor.desktop_check().status == doctor.FAIL
    # the same tool under its other name (qdbus-qt6) counts, here and for the resize
    monkeypatch.setattr(doctor, "which", lambda name: name == "qdbus-qt6" and "/usr/bin/" + name)
    assert doctor.desktop_check().status == doctor.OK
    assert session_mod.kwin_qdbus(lambda name: name == "qdbus-qt6" and "/usr/bin/" + name) \
        == "/usr/bin/qdbus-qt6"
    monkeypatch.setattr(doctor, "which", lambda name: None)
    names = [c.name for c in doctor.environment("arch", "hyprland")]
    assert doctor.desktop_check().name in names
    assert doctor.desktop_check().name not in [c.name for c in doctor.environment("arch", "labwc")]


def test_a_breaking_setting_is_marked_for_the_start_to_refuse(tmp_path, monkeypatch):
    monkeypatch.setattr(gameprefs, "WRITES", True)      # the write is Linux's; Windows only says
    path = tmp_path / "GlobalBasicSettings_13.xml"
    path.write_text('<int name="ControlMode">0</int><int name="PreferredTextSize">3</int>')
    lines = gameprefs.start_lines(False, path, running=lambda: False)
    # Windows adds its look-only "would set" lines after these (dec14-g, AN)
    lines = [line for line in lines if not line.startswith("would set ")]
    assert [line.startswith(gameprefs.BREAKS) for line in lines] == [True, False]
    fixed = gameprefs.start_lines(True, path, running=lambda: False)    # the fix clears it
    assert not any(line.startswith(gameprefs.BREAKS) for line in fixed)


def test_the_fix_is_on_by_default_on_linux_only():
    assert settings.defaults()["guard.fix_game_settings"] is (os.name != "nt")


def test_the_screen_check_says_ok_or_what_is_off():
    ok, line = screen.report(blank(1280, 720))
    assert not ok and "frame 1280x720" in line and "not 1920x1080" in line
    assert "Roblox button was not found" in line and "Honey pill not found" in line
    f = cv2.imread(str(FIX / "in_game.png"))
    if f is None:
        pytest.skip("in_game.png is not in this checkout (private frames)")
    ok, line = screen.report(f)
    assert ok and line.endswith("screen OK") and "Honey pill 294 px (expected 294)" in line
    big = cv2.resize(f, None, fx=1.25, fy=1.25)[:1080, 240:2160]      # a GUI drawn at 125%
    assert screen.pill_width(big) == 368
    assert not screen.report(big)[0]
