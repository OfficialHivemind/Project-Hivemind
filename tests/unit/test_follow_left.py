"""Roblox's "Followed user has left the experience" box ends a follow join
(act/bootstrap.follow_left_waiting, ROADMAP CA6).

NO REAL FRAME OF IT EXISTS: the frame here is drawn -- Roblox's error dialog
as the Error 524 fixture (screens/modal_join_error.png) and the "Disconnected"
dialog of the golden set show it: a dark-grey panel in the middle of a dark
screen, a light title, a grey message and one white button.
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace

import cv2
import numpy as np
import pytest

import hivemind
from hivemind.act import bootstrap
from hivemind.platform import lastserver
from hivemind.vision import screenstate as ss

ROOT = Path(hivemind.__file__).resolve().parents[2]
FIXTURES = ROOT / "tests" / "fixtures"
needs_tesseract = pytest.mark.skipif(shutil.which("tesseract") is None,
                                     reason="tesseract is not installed")


def follow_left_frame(text: str = "Followed user has left the experience") -> np.ndarray:
    """A 1920x1080 frame with Roblox's error dialog saying `text`."""
    f = np.full((1080, 1920, 3), 12, np.uint8)                       # the dimmed game
    cv2.rectangle(f, (576, 324), (1344, 756), (40, 38, 34), -1)      # a darkened loading art
    cv2.rectangle(f, (706, 313), (1344, 670), (60, 60, 60), -1)      # the panel (PANEL_GREY)
    font = cv2.FONT_HERSHEY_SIMPLEX
    cv2.putText(f, "Join Error", (950, 362), font, 0.75, (245, 245, 245), 2, cv2.LINE_AA)
    cv2.line(f, (726, 386), (1324, 386), (200, 200, 200), 1)
    (w, _h), _ = cv2.getTextSize(text, font, 0.62, 1)
    cv2.putText(f, text, (1025 - w // 2, 480), font, 0.62, (205, 205, 205), 1, cv2.LINE_AA)
    cv2.rectangle(f, (726, 609), (1324, 645), (255, 255, 255), -1)   # the one button
    cv2.putText(f, "Leave", (995, 634), font, 0.6, (30, 30, 30), 1, cv2.LINE_AA)
    return f


def says(text: str):
    """A tesseract stand-in that reads `text`."""
    return lambda *a, **k: SimpleNamespace(stdout=text.encode())


# --- the detector ------------------------------------------------------------
@needs_tesseract
def test_the_drawn_box_is_recognised_and_is_a_roblox_dialog():
    frame = follow_left_frame()
    assert bootstrap.follow_left_waiting(frame)
    assert ss.find_modal(frame) is not None       # the same widget the screen reader knows
    assert not bootstrap.agreements_waiting(frame)


@needs_tesseract
@pytest.mark.parametrize("name", [
    "screens/in_game.png", "screens/app_home.png", "screens/modal_join_error.png",
    "golden/disconnect_277-1026.jpg", "bootstrap/updated-agreements.jpg",
    "join/sober_welcome_2026-12-09.png"])
def test_other_screens_and_dialogs_are_not_it(name):
    frame = cv2.imread(str(FIXTURES / name))
    assert frame is not None
    assert not bootstrap.follow_left_waiting(frame)


@pytest.mark.parametrize("read", [
    "Join Error Followed user has left the experience Leave",
    "FOLLOWED USER HAS LEFT THE EXPERIENCE",
    "Fo1lowed user has 1eft the experience",          # digit slips
    "Fo11owed usr has left the experience",           # one phrase gone, other kept
    "Followed user ha5 lfet the experience",          # the other way round
])
def test_one_ocr_slip_still_matches(read):
    assert bootstrap.follow_left_waiting(follow_left_frame(), run=says(read))


@pytest.mark.parametrize("read", [
    "", "Disconnected You have been kicked Leave Reconnect",
    "You do not have permission to join this experience. (Error Code: 524)",
    "Updated Agreements To continue using Roblox"])
def test_other_words_do_not_match(read):
    assert not bootstrap.follow_left_waiting(follow_left_frame(), run=says(read))


def test_nothing_to_read_and_a_missing_tesseract_are_no():
    def missing(*a, **k):
        raise FileNotFoundError("tesseract")
    assert not bootstrap.follow_left_waiting(follow_left_frame(), run=missing)
    assert not bootstrap.follow_left_waiting(None, run=says("followed user"))
    assert not bootstrap.follow_left_waiting(np.zeros((0, 0, 3), np.uint8),
                                             run=says("followed user"))


def test_the_message_is_plain_and_nothing_presses_the_box():
    assert "Followed user has left the experience" in bootstrap.FOLLOW_LEFT
    assert "can't follow them" in bootstrap.FOLLOW_LEFT
    src = Path(bootstrap.__file__).read_text(encoding="utf-8")
    body = src.split("def follow_left_waiting")[1].split("def _box_says")[0]
    assert "click" not in body and "tap(" not in body and "dismiss" not in body


# --- the wiring: a follow join that meets the box ------------------------------
class FakeUI:
    """The app reader: the link's wait sees the box through `give_up`."""

    def __init__(self, waits):
        self.waits = waits

    def frame(self):
        return follow_left_frame()

    def wait_for(self, *states, timeout=0.0, poll=2.0, give_up=None):
        self.waits.append(states)
        if give_up is not None and give_up():
            return ss.Screen.MODAL
        return ss.Screen.MODAL


def bring_up(monkeypatch, tmp_path, *, windows: bool, seen: bool = True,
             server=None):
    waits, noted, looked = [], [], []
    session = SimpleNamespace(
        start=lambda: None, give_back_focus=lambda: "", game_window_open=lambda: True,
        fullscreen_focused=lambda: "", headless=True)
    monkeypatch.setattr(bootstrap.current, "WINDOWS", windows)
    monkeypatch.setattr(bootstrap.current, "make_session", lambda w, h: session)
    monkeypatch.setattr(bootstrap.current, "make_input",
                        lambda s: SimpleNamespace(release_all=lambda: None))
    monkeypatch.setattr(bootstrap.current, "make_panic", lambda release, key: SimpleNamespace(
        start=lambda: SimpleNamespace(reason="fake panic key")))
    monkeypatch.setattr(bootstrap.ss, "load_templates", lambda path: {})
    monkeypatch.setattr(bootstrap, "_launch_windows", lambda *a: None)
    monkeypatch.setattr(bootstrap, "_launch_sober", lambda *a: None)
    monkeypatch.setattr(bootstrap, "connect_capture", lambda *a, **k: (None, None))
    monkeypatch.setattr(bootstrap, "Settings",
                        lambda: SimpleNamespace(get=lambda key, default=None: default))
    monkeypatch.setattr(bootstrap, "AppUI", lambda **k: FakeUI(waits))
    monkeypatch.setattr(bootstrap, "agreements_waiting", lambda f: False)
    monkeypatch.setattr(bootstrap, "sober_welcome_waiting", lambda f: False)

    def follow_left(frame):
        looked.append(frame.shape)
        return seen
    monkeypatch.setattr(bootstrap, "follow_left_waiting", follow_left)
    monkeypatch.setattr(bootstrap.lastserver, "note_result",
                        lambda srv, ok, *a, **k: noted.append(ok))
    monkeypatch.setattr(bootstrap.time, "sleep", lambda s: None)
    ready = bootstrap._bring_up(True, 1920, 1080, tmp_path, True,
                                server=server or lastserver.FollowUser("123456"))
    return ready, waits, noted, looked


def test_windows_follow_join_meeting_the_box_says_it_and_stops(monkeypatch, tmp_path, capsys):
    ready, waits, noted, _ = bring_up(monkeypatch, tmp_path, windows=True)
    out = capsys.readouterr().out
    assert bootstrap.FOLLOW_LEFT in out and "stopping" in out
    assert not ready.ok and ready.reason.startswith(bootstrap.FOLLOW_LEFT)
    assert "back in Bee Swarm" in ready.reason
    assert waits == [(ss.Screen.IN_GAME,)]        # the link's wait only: no other join
    assert noted == [False]                       # noted as a failed link, as before
    assert list((tmp_path / "var" / "join").glob("*.png"))   # its screen kept


def test_linux_follow_join_meeting_the_box_takes_the_usual_join(monkeypatch, tmp_path, capsys):
    ready, waits, noted, _ = bring_up(monkeypatch, tmp_path, windows=False)
    out = capsys.readouterr().out
    assert f"{bootstrap.FOLLOW_LEFT} — the usual join instead" in out
    # the same fallback a failed link takes: the wait for the app home
    assert waits == [(ss.Screen.IN_GAME,), (ss.Screen.APP_HOME, ss.Screen.IN_GAME)]
    assert noted == [False]
    # the box still up there, the start ends said as what it is, not "stuck on modal"
    assert not ready.ok and ready.reason.startswith(bootstrap.FOLLOW_LEFT)


def test_without_the_box_a_failed_follow_join_reads_as_before(monkeypatch, tmp_path, capsys):
    ready, waits, _, _ = bring_up(monkeypatch, tmp_path, windows=True, seen=False)
    out = capsys.readouterr().out
    assert bootstrap.FOLLOW_LEFT not in out
    assert "did not reach the world" in ready.reason


def test_a_share_link_join_never_looks_for_the_box(monkeypatch, tmp_path, capsys):
    ready, _, _, looked = bring_up(monkeypatch, tmp_path, windows=True, seen=False,
                                   server=lastserver.ShareLink("abc"))
    # only stuck()'s look at the final screen, never during the link's wait
    assert len(looked) == 1
    assert ready.reason.startswith(lastserver.LINK_DID_NOT_JOIN)


def test_the_real_tesseract_call_is_the_siblings_own():
    calls = []

    def run(argv, **k):
        calls.append(argv)
        return subprocess.CompletedProcess(argv, 0, stdout=b"Followed user has left the")
    assert bootstrap.follow_left_waiting(follow_left_frame(), run=run)
    assert calls == [["tesseract", "stdin", "stdout", "-l", "afr", "--psm", "6"]]
