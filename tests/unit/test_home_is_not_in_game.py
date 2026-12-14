"""Roblox's home page is not the game (vision/screenstate.classify): its search
box sits where the Honey pill is drawn and its magnifier reads as a 0."""
from pathlib import Path

import cv2
import pytest

import hivemind
from hivemind.vision import screenstate as ss

ROOT = Path(hivemind.__file__).resolve().parents[2]


def test_the_home_pages_search_box_is_not_the_honey_pill():
    path = ROOT / "tests/fixtures/screens/roblox_home_searchbox.png"
    if not path.exists():        # the public repo ships no screenshots
        pytest.skip(f"no {path.name} here")
    frame = cv2.imread(str(path))
    templates = ss.load_templates(ROOT / "data/templates/digits")
    assert ss.hud_present(frame) is False
    assert ss.classify(frame, templates) is not ss.Screen.IN_GAME
