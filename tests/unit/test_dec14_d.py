"""Z. A walk home that ended in a respawn has nothing to convert: said in
those words and marked done, not "refused to press E" and failed (the Windows
run of 14 Dec 2026, docs/team/windows-2026-12-14-first-run-words/Y-REFUSED-E.md).

AB. ROADMAP 18c CP3, look-only: with the hive colour "not sure" and the bee
menu read, one line says what the colour would be. No plan goes by it.
"""
import json
import pathlib
import sys

import hivemind
from hivemind.brain import progression
from hivemind.brain.farm import FarmLoop, NothingToConvert, Read, Reading
from hivemind.telemetry.events import Level, Log, TaskUpdate

REPO = pathlib.Path(hivemind.__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts"))
import run_farm  # noqa: E402

FARM = (REPO / "scripts/run_farm.py").read_text(encoding="utf-8")
CAPACITY = 13_107_071


# ---- Z. the convert after a respawn ---------------------------------------

class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.now += max(0.0, float(seconds))


class Hud:
    """The bag held 196,088 when the convert step began (before the walk
    home), and honey reads steady."""

    def __init__(self, clock):
        self.clock = clock

    def pollen(self):
        self.clock.sleep(1)
        return Reading(Read.OK, 196_088, CAPACITY, "196,088/13,107,071", 0.9)

    def honey(self):
        self.clock.sleep(1)
        return Reading(Read.OK, 8_866_971_670, None, "8,866,971,670", 0.9)


class Keys:
    def __init__(self):
        self.pressed = []

    def tap(self, key, *a, **kw):
        self.pressed.append(key)

    def __getattr__(self, name):
        return lambda *a, **kw: None


class Cycle:
    number = 1
    convert_note = ""
    honey_note = ""
    honey_earned = None
    converted = False
    lost_hud = False
    left_at_empty = False
    bag_at_convert = None


def dwell(answer):
    clock, keys, events = Clock(), Keys(), []
    loop = FarmLoop(object(), Hud(clock), vin=keys, clock=clock, sleep=clock.sleep,
                    emit=events.append, confirm_hive=lambda: answer)
    cycle = Cycle()
    hud = loop.hud
    start = loop._convert_dwell(cycle, None, hud.pollen(), hud.honey())
    return loop, cycle, start, events, keys


def test_the_answer_is_false_to_every_caller_and_says_why():
    answer = NothingToConvert("after the respawn")
    assert not answer and answer.ok is False and answer.text is None
    assert answer.nothing_to_convert == "after the respawn"


def test_after_a_trip_the_respawn_answers_nothing_to_convert():
    after = run_farm.after_the_respawn(True, True)
    assert isinstance(after, NothingToConvert) and not after
    assert isinstance(run_farm.after_the_respawn(1, None), NothingToConvert)
    # before a trip (the route guard) the pad is still the answer
    assert run_farm.after_the_respawn(False, True) is True
    assert run_farm.after_the_respawn(None, False) is False
    assert run_farm.after_the_respawn(None, None) is False
    # all three stranded returns go through it; the old expression is gone
    assert FARM.count("return after_the_respawn(last_plan.get(\"travelled\"),") == 3
    assert 'return bool(not last_plan.get("travelled")' not in FARM


def test_nothing_to_convert_is_said_in_those_words_and_e_is_not_pressed():
    loop, cycle, start, events, keys = dwell(NothingToConvert("after the respawn"))
    assert start is None and keys.pressed == []
    assert cycle.convert_note == ("nothing to convert after the respawn: the bag went "
                                  "with it, so E was not pressed")
    assert "refused" not in cycle.convert_note and "confirmed a hive" not in cycle.convert_note
    assert loop._nothing_left is True
    logs = [e for e in events if isinstance(e, Log)]
    assert [e.message for e in logs] == [f"convert: {cycle.convert_note}"]
    assert logs[0].level is not Level.WARN
    assert not [e for e in events if isinstance(e, TaskUpdate) and e.status == "failed"]


def test_a_plain_false_is_still_the_refusal_and_still_failed():
    loop, cycle, start, events, keys = dwell(False)
    assert start is None and keys.pressed == []
    assert cycle.convert_note.startswith("refused to press E: nothing confirmed a hive")
    assert loop._nothing_left is False
    failed = [e for e in events if isinstance(e, TaskUpdate) and e.status == "failed"]
    assert len(failed) == 1 and failed[0].name == "convert"
    assert [e.level for e in events if isinstance(e, Log)] == [Level.WARN]


def test_the_convert_step_counts_it_as_settled():
    src = (REPO / "src/hivemind/brain/farm.py").read_text(encoding="utf-8")
    at = src.index("start = self._convert_dwell(cycle, report, pollen_before, honey_before)")
    assert "self._nothing_left = False" in src[at - 120:at]
    assert "nothing_to_convert = nothing_to_convert or self._nothing_left" in src[at:at + 500]
    assert src.index("settled = cycle.converted or nothing_to_convert") > at
    # the errand after a convert still needs a CONFIRMED convert, not this
    assert "if errand_is_safe(cycle):" in src
