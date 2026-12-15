"""The respawn confirmation is looked for in the middle box on a 1920x1080
frame (vision/screenstate.RESET_DIALOG_REGION): same answers, ~6x less work."""
import cv2
import numpy as np
import pytest

import hivemind
from hivemind.vision import screenstate as ss
from hivemind.vision import templates as tm
from hivemind.datapaths import data
from pathlib import Path

FIX = Path(hivemind.__file__).resolve().parents[2] / "tests" / "fixtures"


def frame(name):
    path = FIX / name
    if not path.exists():
        pytest.skip(f"{name} is not in this checkout")
    return cv2.imread(str(path))


def template():
    return cv2.imread(str(data("templates", "ui", ss.RESET_DIALOG_TEMPLATE)))


def test_the_box_holds_the_measured_match_with_room():
    x, y, w, h = ss.RESET_DIALOG_REGION
    mx, my, mw, mh = 965, 455, 213, 60           # MEASURED, 27 Sep and the fixture
    assert x + 250 <= mx and mx + mw + 250 <= x + w
    assert y + 100 <= my and my + mh + 100 <= y + h
    assert w * h < 0.2 * 1920 * 1080


def test_same_answers_as_the_whole_frame():
    f = frame("screens/reset_dialog.png")
    whole = tm.find(f, template(), threshold=ss.RESET_DIALOG_THRESHOLD)
    assert whole is not None and (whole.x, whole.y) == (965, 455)
    assert ss.reset_dialog_present(f)
    point = ss.respawn_button_point(f)
    assert point == (whole.x + ss.RESPAWN_BUTTON_OFFSET[0], whole.y + ss.RESPAWN_BUTTON_OFFSET[1])
    world = frame("screens/in_game.png")
    assert not ss.reset_dialog_present(world) and ss.respawn_button_point(world) is None


def test_another_frame_size_is_searched_whole():
    f = frame("screens/reset_dialog.png")
    big = np.zeros((1300, 2200, 3), np.uint8)
    big[200:1280, 250:2170] = f                  # the dialog now at (1215, 655)
    assert ss._reset_region(big) is None
    assert ss.reset_dialog_present(big)
    assert ss.respawn_button_point(big) == (1215 + ss.RESPAWN_BUTTON_OFFSET[0],
                                            655 + ss.RESPAWN_BUTTON_OFFSET[1])


def test_outside_the_box_is_not_seen_on_a_1080_frame():
    """The safe direction: a dialog drawn elsewhere reads as not there, so
    nothing is pressed (act/routes._reset refuses and backs out)."""
    f = frame("screens/reset_dialog.png")
    moved = np.zeros_like(f)
    moved[:, :1920 - 700] = f[:, 700:]           # the dialog now at x 265, left of the box
    assert not ss.reset_dialog_present(moved) and ss.respawn_button_point(moved) is None
