"""The Windows client's HUD with a long Pollen counter is a HUD
(vision/screenstate.hud_present; the slash is 15 px against digits at 12)."""
from pathlib import Path

import cv2
import pytest

import hivemind
from hivemind.vision import screenstate as ss

ROOT = Path(hivemind.__file__).resolve().parents[2]


def test_a_14_glyph_pollen_counter_on_windows_is_still_the_hud():
    path = ROOT / "tests/fixtures/screens/windows_hud_14_glyph_pollen.png"
    if not path.exists():        # the public repo ships no screenshots
        pytest.skip(f"no {path.name} here")
    frame = cv2.imread(str(path))
    assert ss.hud_present(frame) is True
