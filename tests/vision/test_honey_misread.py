"""Honey read through Roblox's red "...has Disabled Trade Requests" banner
(vision/digits.read). MEASURED 16 Dec on
alt-20261216-honey-misread-59738137.png: the translucent banner covers the
top 3 rows of "8,137", those glyphs lost their tops (12 px of 15; the 3 read
as a "5" at 0.576) and its white letters joined the run, so Honey read
"59,73?,15?7???????" at 0.20. It now reads 59,738,137, and reads that were
right -- including Pollen over the bar's RED fill, the same colour as the
banner -- stay as they were."""
from pathlib import Path

import cv2
import pytest

import hivemind
from hivemind.vision import digits
from hivemind.vision import screenstate as ss

ROOT = Path(hivemind.__file__).resolve().parents[2]
FIX = ROOT / "tests/fixtures"
FRAME = FIX / "screens/hud_strip/alt-20261216-honey-misread-59738137.png"


def _load(path: Path):
    if not path.exists():                   # the public repo ships no screenshots
        pytest.skip(f"{path.name} not in this checkout")
    return cv2.imread(str(path))


def _read(frame, region):
    x, y, w, h = ss.hud_region(frame, region)
    templates = ss.load_templates(str(ROOT / "data/templates/digits"))
    return digits.read(frame[y:y + h, x:x + w], templates)


def test_honey_under_the_red_banner_reads_59_738_137():
    frame = _load(FRAME)
    assert ss.hud_present(frame) is True
    text, score = _read(frame, ss.HONEY_REGION)
    assert text == "59,738,137"
    assert score >= 0.55
    assert digits.to_int(text) == 59_738_137


def test_the_banner_letters_are_not_on_the_value_line():
    frame = _load(FRAME)
    x, y, w, h = ss.hud_region(frame, ss.HONEY_REGION)
    roi = frame[y:y + h, x:x + w]
    glyphs = digits.segment(roi, tint=True)
    # the letters start 1 px after the last digit, so only same_line parts them
    assert len(digits.leading_run(glyphs)) > 10
    run = digits.leading_run(digits.same_line(glyphs))
    assert len(run) == 10                            # "59,738,137"
    assert all(g.y > 0 for g in run)                 # the letters sit at row 0


# Reads that were right before this change: Honey and Pollen in golden
# frames, and Pollen over a nearly full (red) and an over-full bag.
KNOWN = [
    ("screens/in_game.png", "honey", 10_216_184),
    ("screens/field_earning.png", "honey", 16_201_128),
    ("screens/in_game.png", "pollen", (445_372, 660_000)),
    ("golden/haste_x7_bag_over-1026.jpg", "pollen", (8_930_814, 8_727_469)),
    ("screens/hud_strip/windows-1069197-12440610-top140.png", "pollen",
     (1_069_197, 12_440_610)),
]


@pytest.mark.parametrize("name, which, want", KNOWN)
def test_known_good_reads_are_unchanged(name, which, want):
    frame = _load(FIX / name)
    region = ss.HONEY_REGION if which == "honey" else ss.POLLEN_REGION
    text, _score = _read(frame, region)
    got = digits.to_int(text) if which == "honey" else digits.parse_fraction(text)
    assert got == want


def test_a_short_letter_left_of_the_number_is_not_the_line():
    # overlay text (h 8 at y 0) to the LEFT of the digits (h 15 at y 11):
    # the line is the tallest glyph's, so the digits stay and the letter goes
    import numpy as np
    blank = np.zeros((1, 1), np.uint8)
    letter = digits.Glyph(0, 0, 5, 8, blank)
    nums = [digits.Glyph(10 + 9 * i, 11, 8, 15, blank) for i in range(3)]
    assert digits.same_line([letter, *nums]) == nums
