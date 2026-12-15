"""The second round of first-hour fixes (docs/team/first-hour-audit.md F4, F8,
F9, F10): places where the bot assumed the owner's free pads and big bags."""
from __future__ import annotations

from pathlib import Path

import hivemind
from hivemind.act import hive
from hivemind.brain import alive, decide, farm
from hivemind.brain.alive import DeathWatch
from hivemind.brain.decide import WORTH_PROTECTING, Planner, Situation
from hivemind.brain.fieldnotes import FieldNotes, Note

REPO = Path(hivemind.__file__).resolve().parents[2]
RUN_FARM = REPO / "scripts" / "run_farm.py"
BIG_BAG = 5_000_000


# ---- F4: a hive-row reading across a taken pad is not kept -----------------

def test_a_taken_pad_reading_is_refused_and_said():
    line = hive.row_speed_refused(21.0, 32.0)
    assert line == ("walk speed: the hive row read 21.0 studs/s, under 0.8 of the 32 "
                    "the settings give — not kept (a taken pad between prompts reads slow)")


def test_the_alts_real_reading_is_kept():
    assert hive.row_speed_refused(27.64, 28.0) is None
    # and the Windows PC's 30.4 against the owner's 32.2
    assert hive.row_speed_refused(30.4, 32.2) is None


def test_no_setting_keeps_the_reading_as_before():
    assert hive.row_speed_refused(21.0, None) is None
    assert hive.row_speed_refused(21.0, 0) is None
    assert hive.ROW_SPEED_MIN_SHARE == 0.8


def test_run_farm_asks_the_guard_before_using_or_saving():
    text = RUN_FARM.read_text(encoding="utf-8")
    assert "settings_walkspeed = walkspeed" in text
    # at the start (a saved reading), for a one-way reading and before the save
    assert text.count("hive_mod.row_speed_refused(") == 4
    save = text.index("atomic_write(WALKSPEED_FILE, json.dumps(\n")
    guard = text.rindex("refused = hive_mod.row_speed_refused(got, settings_walkspeed)", 0, save)
    assert "return" in text[guard:save]


# ---- F8: the death floor scales with the bag -------------------------------

def test_death_floor_small_bags_scale():
    assert alive.death_floor(200) == 50
    assert alive.death_floor(750) == 187


def test_death_floor_unknown_or_big_bag_is_the_old_one():
    for cap in (None, 0, BIG_BAG, 4_000):
        assert alive.death_floor(cap) == alive.DEATH_MIN_POLLEN == 1_000
    assert alive.death_floor(BIG_BAG, farm.DEATH_MIN_POLLEN) == farm.DEATH_MIN_POLLEN


class Pill:
    def __init__(self, value, capacity=None):
        self.value, self.capacity = value, capacity


class Clock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


def _watch(values, capacity):
    clock, seen = Clock(), []
    it = iter(values)
    w = DeathWatch(lambda: Pill(next(it), capacity), on_death=lambda lost, v: seen.append(lost),
                   clock=clock, check_every=0.0)
    for _ in values:
        w.check()
        clock.t += 1.0
    return seen


def test_a_death_with_a_new_players_bag_is_seen():
    assert _watch([150, 0, 0], capacity=200) == [150]


def test_the_same_fall_with_no_capacity_is_not_called_a_death():
    assert _watch([150, 0, 0], capacity=None) == []


# ---- F9: worth protecting and the two 55,000s ------------------------------

def test_worth_protecting_scales_with_small_bags():
    assert decide.worth_protecting_for(200) == 100
    assert decide.worth_protecting_for(750) == 375


def test_worth_protecting_unknown_or_big_is_the_old_one():
    assert decide.worth_protecting_for(None) == WORTH_PROTECTING == 50_000
    assert decide.worth_protecting_for(BIG_BAG) == 50_000
    assert decide.worth_protecting_for(900_000) == 50_000


FIELDS = {
    "pine_tree": {"bees_required": 0, "flowers": 713, "safe": False,
                  "mobs": ["mantis", "mantis", "werewolf"]},
}


def _planner():
    notes = FieldNotes()
    notes.notes["pine_tree"] = Note(field="pine_tree", proven=True, visits=1)
    return Planner(FIELDS, notes, reachable={"pine_tree"})


def test_a_half_full_small_bag_is_banked_before_a_guarded_field():
    p = _planner()
    assert p.decide(Situation(pollen=374, capacity=750)).action == "gather"
    assert p.decide(Situation(pollen=375, capacity=750)).action == "convert"
    # unknown capacity: the old 50,000
    assert p.decide(Situation(pollen=375, capacity=None)).action == "gather"


def test_a_big_bag_planner_threshold_is_unchanged():
    p = _planner()
    assert p.decide(Situation(pollen=WORTH_PROTECTING - 1, capacity=BIG_BAG)).action == "gather"
    assert p.decide(Situation(pollen=WORTH_PROTECTING, capacity=BIG_BAG)).action == "convert"


def test_walk_home_death_scales_with_the_bag():
    assert alive.walk_home_death_counts(105.0, 100.0, 120, None, capacity=200)
    assert not alive.walk_home_death_counts(105.0, 100.0, 100, None, capacity=200)
    assert alive.walk_home_death_counts(105.0, 100.0, 413, None, capacity=750)
    # unknown and big bags: exactly 55,000
    for cap in (None, BIG_BAG):
        assert not alive.walk_home_death_counts(105.0, 100.0, 54_999, None, capacity=cap)
        assert alive.walk_home_death_counts(105.0, 100.0, 55_000, None, capacity=cap)


def test_death_proves_field_scales_in_run_farm():
    assert alive.bag_scaled(55_000, 0.55, 200) == 110
    assert alive.bag_scaled(55_000, 0.55, 750) == 412
    assert alive.bag_scaled(55_000, 0.55, BIG_BAG) == 55_000
    assert alive.bag_scaled(55_000, 0.55, None) == 55_000
    text = RUN_FARM.read_text(encoding="utf-8")
    assert "DEATH_PROVES_FIELD_SHARE = 0.55" in text
    assert "bag_scaled(DEATH_PROVES_FIELD, DEATH_PROVES_FIELD_SHARE, bag_capacity())" in text
    assert "capacity=bag_capacity()))" in text
    assert "worth=decide.worth_protecting_for(capacity)" in text


# ---- F10: a fresh claim clears the walks out's strikes too ------------------

def test_a_fresh_claim_clears_travel_failures_with_the_home_strikes():
    text = RUN_FARM.read_text(encoding="utf-8").replace("\r\n", "\n")
    start = text.index("A NEW PAD'S WALKS HOME ARE NOT THE OLD PAD'S")
    block = text[start:text.index("except Exception:", start)]
    assert "note.travel_failures = 0" in block
    assert "note.home_failures = 0" in block and "note.sight_failures = 0" in block
    # the line it says is unchanged: nothing new shows
    assert "walk-home strikes of" in block
