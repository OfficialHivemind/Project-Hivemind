"""What a first run SAYS (the first Windows run, 14 Dec 2026; the list is
docs/team/windows-2026-12-14-gates-1/RUN3-NEW-USER-LINES.md). Wording and
gating only: nothing here changes a key press or a walk.

T. no empty shop name, "tools are", and one "buying is off" line instead of
   the buying list when economy.buy is off
U. no "paused: Roblox is not the window in front" once the run is ending
V. "slot None" is said in words
W. quests off: no "reading the quest menu", no next read announced
X. the places table is one line when no place can be used
"""
import pathlib
import sys

import hivemind
from hivemind.act.hive import ClaimResult
from hivemind.brain import goals
from hivemind.brain.controls import Controls, FocusGuard
from hivemind.telemetry import milestones

REPO = pathlib.Path(hivemind.__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts"))
import run_farm  # noqa: E402

FARM = (REPO / "scripts/run_farm.py").read_text(encoding="utf-8")


# ---- T. the goal line and the buying lines --------------------------------

def ready_plan(label, shop_label):
    row = goals.Row(key="k", label=label, shop_label=shop_label, cost=1_337_500,
                    state=goals.READY)
    return goals.Plan(rows=[row], honey=8_866_156_616)


def test_a_goal_whose_shop_has_no_name_says_at_its_shop():
    line = ready_plan("Noob/Pro Shop tools", "").headline()
    assert line.startswith("goals: the Noob/Pro Shop tools are ready to buy at its shop "
                           "for 1,337,500 honey")
    assert "at the  for" not in line and "  " not in line


def test_a_named_shop_and_a_singular_goal_read_as_before():
    line = ready_plan("Bubble Mask", "Blue HQ").headline()
    assert line.startswith("goals: the Bubble Mask is ready to buy at the Blue HQ for "
                           "1,337,500 honey")


def test_the_milestone_still_sees_both_verbs():
    pattern = next(entry[1] for entry in milestones.PATTERNS if entry[0] == "goal_ready")
    lines = ("goals: the Noob/Pro Shop tools are ready to buy at its shop for 1",
             "goals: the Bubble Mask is ready to buy at the Blue HQ for 1")
    assert [pattern.match(line).group("what") for line in lines] == [
        "Noob/Pro Shop tools", "Bubble Mask"]


class Off:
    def __init__(self, buy):
        self.buy = buy

    def bool(self, key):
        assert key == "economy.buy"
        return self.buy


def test_buying_off_says_so_once_and_lists_nothing(tmp_path, monkeypatch):
    said = []
    watch = goals.Watch(tmp_path, say=said.append, settings_factory=lambda: Off(False))

    def never(*a, **kw):
        raise AssertionError("the buying list was planned with buying off")
    from hivemind.brain import buyer
    monkeypatch.setattr(buyer, "from_files", never)
    plan = ready_plan("Noob/Pro Shop tools", "")
    watch._say_shopping(plan)
    watch._said_shopping = None            # what `replan` does
    watch._say_shopping(plan)
    assert said == [goals.BUYING_OFF]
    assert said[0].startswith("buying is off") and "economy.buy" in said[0]
    assert not any(line.startswith(("buying:", "buying 1")) for line in said)


def test_buying_on_still_lists_what_it_would_buy(tmp_path, monkeypatch):
    from hivemind.brain import buyer

    class Shopping:
        purchases = []

        def lines(self):
            return ["buying: honey 10; 5 of it kept for the Bubble Mask"]
    monkeypatch.setattr(buyer, "from_files", lambda *a, **kw: Shopping())
    said = []
    watch = goals.Watch(tmp_path, say=said.append, settings_factory=lambda: Off(True))
    watch._say_shopping(ready_plan("Bubble Mask", "Blue HQ"))
    assert said == ["buying: honey 10; 5 of it kept for the Bubble Mask"]


def test_settings_that_cannot_answer_do_not_hide_the_list():
    class Broken:
        def bool(self, key):
            raise KeyError(key)
    assert goals._buying_on(Broken()) is True
    assert goals._buying_on(Off(False)) is False


# ---- U. no "click its window" once the run is ending ----------------------

def test_the_focus_guard_is_silent_once_the_run_is_ending():
    said = []
    controls = Controls()
    guard = FocusGuard(controls, lambda: False, lambda m, warn=False: said.append(m))
    guard.ending = True
    guard.lost()
    guard.tick()
    assert said == [] and guard.pauses == 0 and not controls.paused


def test_the_focus_guard_still_pauses_during_the_run():
    said = []
    controls = Controls()
    guard = FocusGuard(controls, lambda: False, lambda m, warn=False: said.append(m))
    guard.lost()
    assert guard.pauses == 1 and controls.paused
    assert said and said[0].startswith("paused: Roblox is not the window in front")


def test_run_farm_marks_the_ending_before_the_report():
    ran = FARM.index("report = loop.run(cycles=args.cycles)")
    mark = FARM.index("focus_guard.ending = True", ran)
    assert ran < mark < FARM.index("=== report ===", ran)


# ---- V. the claim line -----------------------------------------------------

def test_a_claim_with_no_slot_number_is_said_in_words():
    line = ClaimResult(ok=True, slot=None, hops=2, newly_claimed=True,
                       confirmed_by="pressing E turned the panel into 'make honey'").describe()
    assert line.startswith("slot not measured yet after 2 hops, claimed — confirmed by")
    assert "None" not in line


def test_a_claim_with_a_slot_number_reads_as_before():
    line = ClaimResult(ok=True, slot=3, hops=1, newly_claimed=False,
                       confirmed_by="the panel").describe()
    assert line == "slot 3 after 1 hops, already ours — confirmed by the panel"


# ---- W. quests off ---------------------------------------------------------

def test_quests_off_holds_back_the_two_quest_lines():
    class Quests:
        def __init__(self, on):
            self.on = on

        def bool(self, key):
            assert key == "quests.enabled"
            return self.on
    assert run_farm.quests_switched_on(Quests(True)) is True
    assert run_farm.quests_switched_on(Quests(False)) is False
    assert run_farm.quests_switched_on(object()) is True      # cannot answer: not silenced
    at = FARM.index("quests_on = quests_switched_on(settings)")
    reading = FARM.index('narrate(Log(message=f"reading the quest menu', at)
    assert FARM[at:reading].rstrip().endswith("if quests_on:")
    due = FARM.index('narrate(Log(message=f"the next quest read is', at)
    assert FARM[:due].rstrip().endswith("if quests_on:")
    # the clock itself is still fed: only the line is held back
    assert FARM.index("quest_clock.read(parsed or [])", at) < due


# ---- X. the places table ---------------------------------------------------

def test_the_places_table_is_one_line_when_nothing_is_in_use():
    uses = {f"place_{n}": "switched off" for n in range(14)}
    uses.update({"memory_match": "switched off (economy.memory_match)",
                 "mega_memory_match": "switched off (economy.memory_match)",
                 "sticker_stack": "read only, never pressed",
                 "blender": "read only, never pressed",
                 "stockings": "read only, never pressed"})
    line = run_farm.places_idle_line(uses)
    assert line == ("places: 19 known, none in use this run (16 switched off in Settings, "
                    "3 only ever read, never pressed); the full list prints once one is "
                    "switched on")


def test_one_place_in_use_prints_the_whole_table():
    uses = {"wealth_clock": "every 1h", "samovar": "switched off",
            "blender": "read only, never pressed"}
    assert run_farm.places_idle_line(uses) == ""
    assert run_farm.places_idle_line({"x": "not walked to: needs 25 bees"}) == ""
    assert run_farm.places_idle_line({}) == ""


def test_the_table_asks_for_the_one_line_first():
    at = FARM.index("summary = places_idle_line(uses)")
    assert at < FARM.index('print(f"  places, in the order they are used', at)
    assert "return" in FARM[at:at + 160]
