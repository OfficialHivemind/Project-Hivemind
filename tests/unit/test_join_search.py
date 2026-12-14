"""When Bee Swarm's tile is not on the app's home, search for it -- but Enter
only after the box reads back the query (2026-10-21)."""
import pytest
import numpy as np

from hivemind.act import join


class FakeInp:
    def __init__(self, did):
        self.did = did

    def type_text(self, text):
        self.did.append(("type", text))


class FakeUI:
    def __init__(self):
        self.did = []
        self.inp = FakeInp(self.did)

    def click(self, x, y, settle=1.2):
        self.did.append(("click", x, y))

    def frame(self):
        return np.zeros((720, 1280, 3), np.uint8)

    def search(self, text):
        self.did.append(("search", text))

    def submit(self):
        self.did.append("enter")

    def back(self):
        self.did.append("escape")


def test_enter_only_when_the_box_reads_the_query(monkeypatch):
    import hivemind.act.shoplook as shoplook
    ui = FakeUI()
    monkeypatch.setattr(shoplook, "_ocr_line", lambda f, box, psm=7: "Discover avatars")
    assert join.search_for_the_game(ui, np.zeros((10, 10, 3), np.uint8), lambda t: None) is None
    assert "enter" not in ui.did and "escape" in ui.did


def test_a_read_back_query_presses_enter_and_clicks_only_a_matching_tile(monkeypatch):
    import hivemind.act.shoplook as shoplook
    ui = FakeUI()
    monkeypatch.setattr(shoplook, "_ocr_line", lambda f, box, psm=7: "Bee Swarm Simulator")
    monkeypatch.setattr(join, "TILE_LOOK_SECONDS", 0.0)
    monkeypatch.setattr(join, "find_bss_tile", lambda frame, tile: None)
    assert join.search_for_the_game(ui, np.zeros((10, 10, 3), np.uint8), lambda t: None) is None
    assert ui.did[0][0] == "click" and ui.did[1] == ("type", join.SEARCH_QUERY)
    assert ui.did[2] == "enter"


def test_a_1280_frame_position_is_clicked_in_the_1920_output():
    """2026-10-21: a click at the 1280 frame's x 675 landed at ~455."""
    small = np.zeros((720, 1280, 3), np.uint8)
    big = np.zeros((1080, 1920, 3), np.uint8)
    assert join.to_input(small, 675, 27) == (1012, 40)
    assert join.to_input(big, 675, 27) == (675, 27)        # a full frame is unchanged


def test_the_top_result_is_opened_only_when_it_reads_bee_swarm_by_onett():
    """2026-10-21: the results lead with a large card the thumbnail
    template cannot match; its title line is read instead."""
    frame = np.zeros((720, 1280, 3), np.uint8)
    hit = join.top_result_is_bss(frame, ocr=lambda f, box: "Bee Swarm Simulator By Onett g")
    assert hit is not None and hit.centre == (380, 320)
    assert join.top_result_is_bss(frame, ocr=lambda f, box: "Bee Swarm Simulator Ascended") is None
    assert join.top_result_is_bss(frame, ocr=lambda f, box: "Build A Bee Empire Sponsored") is None


@pytest.mark.skipif(__import__("shutil").which("tesseract") is None, reason="tesseract is not installed")
@pytest.mark.parametrize("name", ["search_results_2026-10-21.png",      # a 1280x720 page
                                  "search_results_2026-12-09.png"])     # a 1920x1080 page, the new thumbnail
def test_the_kept_results_pages_read_bee_swarm_by_onett_at_both_sizes(name):
    """2026-12-09: the box was a share of the frame, so on a 1920x1080 page it
    read the row below; with Bee Swarm's thumbnail changed that ended every join."""
    import cv2
    from pathlib import Path
    fixtures = Path(__file__).resolve().parents[1] / "fixtures"
    hit = join.top_result_is_bss(cv2.imread(str(fixtures / "join" / name)))
    assert hit is not None and hit.centre == (380, 320)
    assert join.top_result_is_bss(cv2.imread(str(fixtures / "screens" / "app_home.png"))) is None


def test_the_grid_of_results_opens_only_the_tile_named_bee_swarm_simulator():
    """13 Dec: the results became a grid; the real game is the tile named
    exactly 'Bee Swarm Simulator' with thousands playing, not the test realm,
    'Paradise!', the fan showcase or 'Steal a Bee Swarm Simulator'."""
    import shutil
    from pathlib import Path
    import cv2
    import numpy as np
    from hivemind.act import join
    if shutil.which("tesseract") is None:
        pytest.skip("needs tesseract")
    frame = np.full((1080, 1920, 3), 255, np.uint8)
    frame[100:600] = cv2.imread(str(Path(__file__).resolve().parents[1]
                                    / "fixtures" / "join_results_grid.jpg"))
    hit = join.grid_result_is_bss(frame)
    assert hit is not None and hit.centre == (418 + 135, 322 - 85)
    # the same name with a tiny player count is a copy, not the game
    fake = {"name": "Bee Swarm Simulator", "stats": "93% 1"}
    ocr = lambda f, box: fake["name"] if box[3] - box[1] == 26 else fake["stats"]
    assert join.grid_result_is_bss(frame, ocr=ocr) is None
    fake["stats"] = "95% 88.8K"
    assert join.grid_result_is_bss(frame, ocr=ocr) is not None
    assert join.grid_result_is_bss(np.full((1080, 1920, 3), 255, np.uint8)) is None
