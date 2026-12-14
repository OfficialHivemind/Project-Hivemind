"""The HUD is on screen with a 7-digit bag on Windows (run 21, 15 Dec): the
run stopped "the game HUD did not appear" with both pills in plain view."""
from pathlib import Path

import cv2
import numpy as np
import pytest

import hivemind
from hivemind.vision import digits, screenstate as ss

ROOT = Path(hivemind.__file__).resolve().parents[2]
STRIP = ROOT / "tests/fixtures/screens/hud_strip/windows-1069197-12440610-top140.png"


def _frame():
    if not STRIP.exists():                  # the public repo ships no screenshots
        pytest.skip("no strip here")
    top = cv2.imread(str(STRIP))
    frame = np.zeros((1080, 1920, 3), np.uint8)
    frame[:top.shape[0]] = top
    return frame


def test_the_hud_is_seen():
    assert ss.hud_present(_frame())


def test_and_the_bag_reads():
    frame = _frame()
    x, y, w, h = ss.hud_region(frame, ss.POLLEN_REGION)
    templates = ss.load_templates(ROOT / "data" / "templates" / "digits")
    text, _score = digits.read(frame[y:y + h, x:x + w], templates)
    assert digits.parse_fraction(text) == (1_069_197, 12_440_610), text
