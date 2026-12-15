"""A row of other players' filled hives is the hive row (alt account, public
server, 15 Dec: three walks home ended at the ramp and gave up)."""
from pathlib import Path

import cv2
import pytest

import hivemind
from hivemind.act import hive

ROOT = Path(hivemind.__file__).resolve().parents[2]
SHOTS = ROOT / "tests/fixtures/screens/hive_row"


def _shot(name):
    if not (SHOTS / name).exists():          # the public repo ships no screenshots
        pytest.skip(f"no {name} here")
    return cv2.imread(str(SHOTS / name))


def test_a_filled_row_is_seen_where_the_old_count_is_not():
    frame = _shot("public-filled-row.jpg")
    assert hive.hive_bearing(frame)[1] < 8_000          # why it gave up
    assert hive.filled_hive_in_view(frame)[0]


def test_away_from_the_row_it_is_not():
    assert not hive.filled_hive_in_view(_shot("away-black-bear.jpg"))[0]


def test_a_fields_flat_wall_is_not_the_honeycomb():
    """Homing by sight walked into Sunflower's flat yellow wall and strafed
    along it (alt, 15 Dec)."""
    assert hive.yellow_edges(_shot("flat-field-wall.jpg")) < hive.HONEYCOMB_EDGES_MIN
    assert hive.yellow_edges(_shot("public-filled-row.jpg")) > hive.HONEYCOMB_EDGES_MIN


def test_a_hive_painted_round_its_cells_is_the_row_too():
    """The alt's next public pad (15 Dec): 14-17 cells, under the cell count,
    and edges per thousand yellow of 736."""
    assert hive.filled_hive_in_view(_shot("public-painted-row.jpg"))[0]


def test_a_filled_hive_only_partly_on_screen_is_the_row():
    """Alt run 041, 15 Dec: 18,803 yellow px, under the 20,000 the edge count
    asked; three walks home gave up there with the bag."""
    assert hive.filled_hive_in_view(_shot("public-partial-row.jpg"))[0]
