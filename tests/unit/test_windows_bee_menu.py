"""The Windows client's bee menu page (run 7, 2026-12-14): its crop begins on
a one-pixel dark border, and the rows must still be found and the header read."""
import shutil
from pathlib import Path

import cv2
import pytest

import hivemind
from hivemind.vision import beemenu as bm

FIX = Path(hivemind.__file__).resolve().parents[2] / "tests/fixtures/beemenu"


def _page(name):
    path = FIX / name
    if not path.exists():
        pytest.skip("fixture pictures are not in this copy")
    return cv2.imread(str(path))


def test_the_windows_page_shows_its_rows():
    assert bm.bee_rows(_page("windows-top-44-bees.png")) == [336, 466, 596]


def test_the_linux_page_reads_as_before():
    assert bm.bee_rows(_page("top-34-bees.png")) == [336, 466, 596]


def test_the_windows_header_reads():
    if not shutil.which(bm.TESSERACT):
        pytest.skip("no tesseract here")
    assert bm.ocr_header(_page("windows-top-44-bees.png")) == (44, 36)


def test_a_try_that_failed_on_older_code_is_tried_again(tmp_path):
    from hivemind.act import inventory as it
    code = tmp_path / "code.py"
    code.write_text("old")
    tried = tmp_path / "tried.json"
    it.note_try(tried, it.InventoryRead(reason="no rows", no_marker=True),
                clock=lambda: 1000.0, code_paths=(code,))
    assert it.not_due(tried, 3600, clock=lambda: 1100.0, code_paths=(code,)).startswith("tried")
    code.write_text("fixed")
    assert it.not_due(tried, 3600, clock=lambda: 1100.0, code_paths=(code,)) == ""
    it.note_try(tried, it.InventoryRead(ok=True), clock=lambda: 1200.0, code_paths=(code,))
    code.write_text("newer")
    assert it.not_due(tried, 3600, clock=lambda: 1300.0, code_paths=(code,)).startswith("tried")
