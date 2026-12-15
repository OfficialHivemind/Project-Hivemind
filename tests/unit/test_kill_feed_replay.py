"""tools/kill_feed_replay.py's rule, without the classifier (it needs the model).

Lines cut from the Windows run 23 of 15 Dec 2026, trip 6 and trip 2."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("kill_feed_replay",
                                              ROOT / "tools" / "kill_feed_replay.py")
replay = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(replay)

LINES = [
    "05:32:03  reward feed: a Ladybug was defeated, but no Ladybug lives in the sunflower (data/knowledge/mobs.yaml) — no timer booked",
    "05:32:03  reward feed: the Ladybug dropped 220 bond",
    "05:52:10  reward feed: a Ladybug was defeated in the mushroom (named by the feed while gathering) — back in 5.5 min",
    "    threat eye: not counting a red attack disc",
]
HOMES = {"ladybug": {"mushroom", "clover", "strawberry"}, "sunflower_bug": {"sunflower"}}


def test_kill_lines_are_read_with_their_time_and_mob():
    assert replay.kills(LINES) == [(5 * 3600 + 32 * 60 + 3, "ladybug"),
                                   (5 * 3600 + 52 * 60 + 10, "ladybug")]


def test_a_feed_line_soon_after_another_fields_kill_is_held_and_later_it_is_not():
    k = replay.kills(LINES)
    at = 5 * 3600 + 32 * 60 + 15                  # 12 s after the 05:32:03 kill
    assert replay.held(at, "mushroom", k, 20, "sunflower", HOMES) == (k[0][0], "ladybug")
    assert replay.held(at, "mushroom", k, 10, "sunflower", HOMES) is None


def test_the_same_second_counts_and_our_own_field_is_never_held():
    k = replay.kills(LINES)
    at = 5 * 3600 + 52 * 60 + 10
    assert replay.held(at, "mushroom", k, 10, "sunflower", HOMES) == (at, "ladybug")
    assert replay.held(at, "sunflower", k, 30, "sunflower", HOMES) is None


def test_a_kill_of_a_mob_that_lives_in_our_field_does_not_hold():
    k = [(100, "sunflower_bug")]
    assert replay.held(105, "mushroom", k, 30, "sunflower", HOMES) is None


def test_the_classifier_agrees_only_by_a_majority_for_the_named_field():
    assert replay.agrees("mushroom", ["mushroom", "mushroom", "rose"]) is True
    assert replay.agrees("mushroom", ["rose", "rose", "mushroom"]) is False
    assert replay.agrees("mushroom", []) is None


def test_mob_homes_reads_the_knowledge_file():
    homes = replay.mob_homes()
    assert {"mushroom", "clover", "strawberry"} <= homes["ladybug"]
    assert "sunflower" not in homes["ladybug"]
