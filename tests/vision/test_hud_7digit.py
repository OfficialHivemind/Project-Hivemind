"""The HUD with a 3-digit / 7-digit bag and a rate (vision/screenstate.hud_present).
MEASURED 16 Dec on alt-20261216-no-hud-7digit-bag.png: Pollen
"531/1,204,358 (+1,032/sec)" is 24 glyphs; the rate's small glyphs and the
commas pulled the median width to 6 against digits 8 wide, so the slash
(w 6, h 17) failed "at most 0.8 of a digit" and a 6-hour run said "no HUD" 34
times with both pills in plain view."""
from pathlib import Path

import cv2
import pytest

import hivemind
from hivemind.vision import screenstate as ss

ROOT = Path(hivemind.__file__).resolve().parents[2]
SCREENS = ROOT / "tests/fixtures/screens"
FRAME = SCREENS / "hud_strip/alt-20261216-no-hud-7digit-bag.png"

# Non-game screens hud_present must still refuse (the store/game page, the
# Roblox app home and its search box, loading, the join-error modal, menus).
NEGATIVES = ["app_home", "roblox_home_searchbox", "game_page_top",
             "game_page_servers_row", "loading_splash", "loading_escape_menu",
             "loading_headless", "modal_join_error", "escape_menu",
             "reset_dialog", "servers_drawer_private", "servers_drawer_public"]


def _load(path: Path):
    if not path.exists():                   # the public repo ships no screenshots
        pytest.skip(f"{path.name} not in this checkout")
    return cv2.imread(str(path))


def test_the_hud_is_seen_with_a_seven_digit_bag_and_a_rate():
    assert ss.hud_present(_load(FRAME)) is True


@pytest.mark.parametrize("name", NEGATIVES)
def test_non_game_screens_still_say_no(name):
    assert ss.hud_present(_load(SCREENS / f"{name}.png")) is False
