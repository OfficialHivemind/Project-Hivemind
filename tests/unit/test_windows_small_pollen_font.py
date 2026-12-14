"""The Windows client's 9 px Pollen digits read (vision/digits; the *_win*.png
templates). MEASURED 14 Dec 2026: its "5" scored 0.55 against Linux-cut
templates and was dropped, so a 14-glyph counter read '?70,930/11,107,688'."""
from pathlib import Path

import cv2
import pytest

import hivemind
from hivemind.vision import digits, screenstate as ss

ROOT = Path(hivemind.__file__).resolve().parents[2]
PILLS = ROOT / "tests" / "fixtures" / "screens" / "pollen_pill"
WANT = {"windows-small-154275-11107688.png": (154_275, 11_107_688),
        "windows-small-570930-11107688.png": (570_930, 11_107_688),
        "windows-small-186235-12406246.png": (186_235, 12_406_246)}


@pytest.mark.parametrize("name", sorted(WANT))
def test_a_windows_pollen_pill_reads_back(name):
    if not (PILLS / name).exists():          # the public repo ships no screenshots
        pytest.skip(f"no {name} here")
    templates = ss.load_templates(ROOT / "data" / "templates" / "digits")
    text, score = digits.read(cv2.imread(str(PILLS / name)), templates)
    assert digits.parse_fraction(text) == WANT[name], text
    assert score >= 0.7


def test_no_comma_was_added_for_it():
    """A comma cut at that size, scaled to a digit's height, read Linux's 5 as
    a comma: 87 of 1,016 live reads changed. Digits only."""
    assert not list((ROOT / "data" / "templates" / "digits").glob("comma_win*.png"))


def test_two_fours_that_touch_are_two_digits():
    """Runs 8, 14 and 17 on Windows, 15 Dec: '55,118/12,440,610' read
    '12,??10,610', then '12,662,764' and '12,406,246' in the respawn rule.
    The '44' is one blob 16 px wide; after a comma a group is three digits."""
    name = "windows-small-55118-12440610.png"
    if not (PILLS / name).exists():
        pytest.skip(f"no {name} here")
    templates = ss.load_templates(ROOT / "data" / "templates" / "digits")
    text, score = digits.read(cv2.imread(str(PILLS / name)), templates)
    assert digits.parse_fraction(text) == (55_118, 12_440_610), text
    assert score >= 0.6
