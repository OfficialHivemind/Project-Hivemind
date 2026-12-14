"""tools/windows_screens.py: the read-only REL-D sitting. The live path is
driven here with a pretend capture; nothing in it can press a key."""
from __future__ import annotations

import ast
import sys
from pathlib import Path

import numpy as np
import pytest

import hivemind

ROOT = Path(hivemind.__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import windows_screens as ws  # noqa: E402

FIX = ROOT / "tests" / "fixtures"


def test_it_never_imports_an_input_module_or_presses_anything():
    """Read-only is a property of the file: no input backend, no key call."""
    source = (ROOT / "tools" / "windows_screens.py").read_text(encoding="utf-8")
    names = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.ImportFrom):
            names.add(node.module or "")
            names.update(a.name for a in node.names)
        elif isinstance(node, ast.Import):
            names.update(a.name for a in node.names)
        elif isinstance(node, ast.Attribute):
            names.add(node.attr)
    banned = {"input", "hivemind.platform.input", "hivemind.platform.win.input", "bootstrap",
              "press", "tap", "hold", "click", "focus_game", "SetForegroundWindow", "SendInput"}
    assert not names & banned, names & banned


def test_every_screen_names_checks_that_exist_and_keys_are_unique():
    keys = [s.key for s in ws.SCREENS]
    assert len(keys) == len(set(keys))
    for s in ws.SCREENS:
        assert set(s.checks) <= set(ws.CHECKS), s.key
    # the lead's list (STATUS 2026-12-14 10:00, job C)
    assert {"hive_pad", "field", "quest_menu", "inventory", "dispenser", "red_cannon",
            "ant_panel", "sprinkler_refused"} <= set(keys)


def test_the_sitting_saves_each_frame_untouched_and_skips_on_s(tmp_path):
    frame = np.zeros((1080, 1920, 4), np.uint8)
    frame[..., 1] = 200
    answers = iter(["", "", "s"])            # screen 1: ready, next; screen 2: skip
    said, slept = [], []
    screens = (ws.Screen("one", "show one", world=False), ws.Screen("two", "show two"))
    results = ws.sit(tmp_path, lambda: frame, ask=lambda _: next(answers), say=said.append,
                     sleep=slept.append, countdown=2, screens=screens)
    import cv2
    kept = cv2.imread(str(tmp_path / "one.png"))
    assert kept.shape == (1080, 1920, 3) and (kept == frame[:, :, :3]).all()
    assert slept == [1.0, 1.0]
    assert [r.status for r in results] == [ws.PASS, ws.MISSING]
    assert not (tmp_path / "two.png").exists()


def test_r_takes_the_frame_again(tmp_path):
    shots = iter([np.zeros((1080, 1920, 4), np.uint8), np.full((1080, 1920, 4), 9, np.uint8)])
    answers = iter(["", "r", "", ""])
    ws.sit(tmp_path, lambda: next(shots), ask=lambda _: next(answers), say=lambda _: None,
           sleep=lambda _: None, countdown=0, screens=(ws.Screen("one", "x", world=False),))
    import cv2
    assert int(cv2.imread(str(tmp_path / "one.png")).max()) == 9


def test_a_reader_that_raises_is_a_failed_check_not_a_crash(tmp_path, monkeypatch):
    import cv2
    path = tmp_path / "x.png"
    cv2.imwrite(str(path), np.zeros((1080, 1920, 3), np.uint8))

    def boom(frame):
        raise ValueError("no")
    monkeypatch.setitem(ws.CHECKS, "pad", boom)
    result = ws.examine(ws.Screen("x", "x", ("pad",), world=False), path)
    assert result.status == ws.FAIL and "ValueError: no" in result.checks[0].detail


def test_a_missing_folder_frame_is_missing_and_the_report_lists_it(tmp_path):
    results = ws.from_folder(tmp_path)
    assert {r.status for r in results} == {ws.MISSING}
    text = ws.report(results, (True, "9 passed"), mode="saved", seconds=3, when="now")
    assert "0 pass, 0 fail, 9 missing" in text and "dispenser_full (optional)" in text
    assert "GREEN" in text and "9 passed" in text


def test_the_dry_run_passes_the_measured_linux_frames():
    """The proof before the day: the layout, buttons, HUD and template checks
    on the repo's own frames. OCR checks are left to the tool's own run."""
    if not (FIX / "screens" / "hive_make_honey.png").exists():
        pytest.skip("private frames are not in this checkout")
    by_key = {r.screen.key: r for r in ws.dry_run()}
    for key in ("hive_pad", "field", "quest_menu", "dispenser", "red_cannon"):
        ocr = ("tesseract", "TEXT READ")
        bad = [c for c in by_key[key].checks
               if c.status == ws.FAIL and not any(word in c.name for word in ocr)]
        assert not bad, (key, bad)
    assert by_key["inventory"].status == ws.MISSING        # no kept frame of it yet


def test_the_first_lines_say_quality_and_size_and_stop_a_wrong_picture():
    """STATUS 2026-12-14 11:00 job G: before the owner walks anywhere."""
    good = np.zeros((1080, 1920, 4), np.uint8)
    go, lines = ws.first_lines(good, "6")
    assert go and lines[0].startswith("Graphics Quality: 6") and "Set it to 10 yourself" in lines[0]
    assert lines[1] == "Game picture: 1920x1080"
    go, lines = ws.first_lines(good, "10")
    assert go and lines[0] == "Graphics Quality: 10"
    go, lines = ws.first_lines(np.zeros((1017, 1904, 4), np.uint8), "")
    assert not go and "could not be read" in lines[0]
    assert lines[-1].startswith("STOP: the game picture is 1904x1017, not 1920x1080")
