"""tools/leaving.py: one line a trip, from the farm log's own lines.

The log lines below are cut from the Windows runs of 15 Dec 2026 (run 23,
trips 2 and 3, and run 22 trip 1), shortened; nothing in them names a player.
"""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("leaving", ROOT / "tools" / "leaving.py")
leaving = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(leaving)

LOG = """\
05:31:10  cycle 2: Natro's start for sunflower
05:31:20  sprinkler: placed — hotbar slot 1 dimmed (the game took it) and the game said nothing against it
05:31:26  I am in the sunflower field (feed)
05:31:26  I am in the sunflower field (95% sure, feed, 0s ago) · facing 90° right of spawn heading · shift lock off
05:32:03  reward feed: a Ladybug was defeated, but no Ladybug lives in the sunflower (data/knowledge/mobs.yaml) — no timer booked
05:32:15  I am in the mushroom field (feed)
    sprinkler anchor would: nothing (no sprinkler in view)
05:32:54  I am in the dandelion field (feed)
05:34:57  the trip aimed at sunflower: banked
05:35:32  I am in the sunflower field (feed)
05:35:37  sprinkler: refused — 'You must be standing in a field to build a Sprinkler' (red 0.14 of the notice column)
05:35:40  sprinkler: already standing — the game: 'Cannot place sprinklers this close to eachother.'
05:36:30  I am in the mushroom field (feed)
05:39:19  cycle 3: Natro's start for sunflower
05:40:00  joined with share?code=PLACEHOLDER-NOT-A-LINK
05:40:29  sprinkler: placed — hotbar slot 1 dimmed (the game took it)
05:41:02  I am in the sunflower field (feed)
05:43:49  the trip aimed at sunflower: banked
"""


def _lines():
    return LOG.splitlines()


def test_trips_split_at_the_first_sprinkler_line_and_end_at_the_trip_line():
    got = list(leaving.trips(_lines()))
    assert [(n, press, end - start) for n, press, start, end, _feed in got] == [
        (1, "placed", 217), (2, "refused", 222), (3, "placed", 200)]


def test_only_feed_lines_count_not_the_status_line_and_not_an_untimed_line():
    first = next(iter(leaving.trips(_lines())))
    assert [(s, field) for s, field, _i in first[4]] == [
        (6, "sunflower"), (55, "mushroom"), (94, "dandelion")]


def test_a_feed_line_before_the_sprinkler_press_is_not_in_the_trip():
    # 05:35:32 "sunflower" is before trip 2's sprinkler line: the trip's first
    # feed line is the mushroom at 53 s.
    second = list(leaving.trips(_lines()))[1]
    assert [(s, field) for s, field, _i in second[4]] == [(53, "mushroom")]


def test_the_already_standing_line_does_not_start_another_trip():
    assert len(list(leaving.trips(_lines()))) == 3


def test_main_prints_the_leaving_and_the_lines_before_it_and_never_a_code_line(tmp_path, capsys, monkeypatch):
    log = tmp_path / "farm23.log"
    log.write_text(LOG, encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["leaving.py", str(log), "--before", "2"])
    assert leaving.main() == 0
    out = capsys.readouterr().out
    assert "farm23.log trip 1 | placed | 217 s | left: 55 mushroom | sunf@6 mush@55 dand@94" in out
    assert "farm23.log trip 2 | refused | 222 s | left: 53 mushroom | mush@53" in out
    assert "farm23.log trip 3 | placed | 200 s | left: none | sunf@33" in out
    assert "    05:32:03  reward feed: a Ladybug was defeated" in out
    assert "code=" not in out
