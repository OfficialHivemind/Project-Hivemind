"""The empty-bag prompt on the Windows client is the hive pad (15 Dec: the
Linux cut scored 0.407 to 0.582 there, under its 0.55, on 33 of 38 pictures
taken on our own pad). Tesseract is not asked: the template must do it."""
from pathlib import Path

import cv2
import numpy as np
import pytest

import hivemind
from hivemind.vision import screenstate as ss

ROOT = Path(hivemind.__file__).resolve().parents[2]
BANDS = ROOT / "tests/fixtures/screens/empty_prompt"


def _frame(name):
    if not (BANDS / name).exists():          # the public repo ships no screenshots
        pytest.skip(f"no {name} here")
    top = cv2.imread(str(BANDS / name))
    frame = np.zeros((1080, 1920, 3), np.uint8)
    frame[:top.shape[0]] = top
    return frame


@pytest.mark.parametrize("name", ["windows-005314-top260.png", "windows-040602-top260.png"])
def test_the_windows_empty_prompt_is_the_pad_without_reading_its_words(name, monkeypatch):
    monkeypatch.setattr(ss, "empty_bag_banner_says_so", lambda frame, **kw: False)
    assert ss.make_honey_present(_frame(name))


def test_a_blank_screen_is_not_the_pad(monkeypatch):
    monkeypatch.setattr(ss, "empty_bag_banner_says_so", lambda frame, **kw: False)
    assert not ss.make_honey_present(np.zeros((1080, 1920, 3), np.uint8))
