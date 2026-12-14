"""Nothing about one particular account is assumed on a fresh install: the
bee count, the hive colour, a glider, the convert time, the goal list."""
import yaml

from hivemind.brain import decide, farm, knowledge, progression
from hivemind.brain import goals as goals_mod
from hivemind.world import settings as settings_mod
from hivemind.world.settings import ACCOUNT_WAS, Settings, defaults


def test_the_shipped_defaults_assume_no_account():
    d = defaults()
    assert d["hive.bees"] == 0 and d["move.has_glider"] is False
    assert d["progression.hive"] == "not sure"
    assert goals_mod.load()["default_order"] == ["hive_slot"]


def test_the_convert_dwell_goes_on_while_the_counter_is_falling():
    """A slow hive: 600k pollen, 2,000 a second, read every 2 s on a fake clock."""
    now, pollen, low, fell_at = 0.0, 600_000, 600_000, None
    while not farm.dwell_over(now, 100.0, None if fell_at is None else now - fell_at):
        now += 2.0
        pollen = max(0, pollen - 4_000)
        if pollen < low:
            low, fell_at = pollen, now
    # it ended once the counter had stood still for the window, not at 100 s
    assert pollen == 0 and 300.0 < now < 300.0 + farm.CONVERT_FALLING_SECONDS + 4.0
    # a counter that never fell, or stopped long ago, ends at the ceiling
    assert farm.dwell_over(100.0, 100.0, None) and farm.dwell_over(100.0, 100.0, 60.0)
    assert not farm.dwell_over(99.0, 100.0, None)
    # and one still falling ends at the hard cap all the same
    assert not farm.dwell_over(899.0, 100.0, 1.0) and farm.dwell_over(900.0, 100.0, 1.0)


def test_the_typed_bee_count_is_the_standing_count(tmp_path, monkeypatch):
    path = tmp_path / "settings.yaml"
    path.write_text(yaml.safe_dump({"hive.bees": 35}))
    monkeypatch.setattr(settings_mod, "CONFIG", path)
    monkeypatch.setattr(knowledge, "account", lambda: {"hive": {"bees": 12}})
    knowledge._told_bees.cache_clear()
    assert knowledge.told_bees() == 35 and knowledge.standing().bees == 35
    path.write_text(yaml.safe_dump({"hive.bees": 0}))        # not sure: the file's count
    knowledge._told_bees.cache_clear()
    assert knowledge.standing().bees == 12
    monkeypatch.setattr(knowledge, "account", lambda: {})
    assert knowledge.standing().bees is None                 # never an invented number
    knowledge._told_bees.cache_clear()


def test_the_hive_colour_is_the_players_and_not_sure_weights_nothing(tmp_path, monkeypatch):
    monkeypatch.setattr(knowledge, "account", lambda: {})
    path = tmp_path / "settings.yaml"
    assert progression.hive_colour(Settings(path)) is None   # a fresh install
    path.write_text(yaml.safe_dump({"progression.hive": "red"}))
    assert progression.hive_colour(Settings(path)) == "red"
    petals = {"red": 80, "blue": 10, "white": 10}
    red, blue = decide.worth_for("red"), decide.worth_for("blue")
    assert blue is decide.COLOUR_WORTH
    assert decide.colour_worth(petals, red) > 0.8 > 0.5 > decide.colour_worth(petals, blue)
    assert decide.worth_for("white") is None and decide.worth_for(None) is None


def test_the_old_behaviour_can_be_pinned(tmp_path):
    """ACCOUNT_WAS is what the bot did before; typed as settings it is accepted."""
    path = tmp_path / "settings.yaml"
    path.write_text(yaml.safe_dump(ACCOUNT_WAS))
    s = Settings(path)
    assert not s.problems and progression.hive_colour(s) == "blue"
    assert s.bool("move.has_glider")
    data = goals_mod.load()
    names = goals_mod._names(s.get("goals.order"))
    assert len(names) == 11 and names[0] == "porcelain_dipper"
    assert all(n.startswith("hive_slot") or goals_mod.goal_key(n, data) for n in names)


def test_the_first_run_asks_the_account_questions_and_saves_them():
    import os
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    import pytest
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication
    from hivemind.gui.firstrun import ACCOUNT, AccountBox
    _app = QApplication.instance() or QApplication([])

    class Panel:
        values = {"hive.bees": 7}
        saved: dict = {}

        def set_value(self, key, value):
            self.saved[key] = value

    box = AccountBox(Panel())
    assert set(box.inputs) == {k for k, _l, _w in ACCOUNT} == {
        "move.walkspeed", "hive.bees", "move.has_glider"}
    assert box.inputs["hive.bees"].value() == 7
    box.inputs["hive.bees"].setValue(35)
    box.inputs["move.walkspeed"].setValue(30.5)
    box.inputs["move.has_glider"].setChecked(True)
    assert Panel.saved == {"hive.bees": 35, "move.walkspeed": 30.5, "move.has_glider": True}
    # a whole number typed for the speed still gets the decimal box, unclipped
    Panel.values = {"move.walkspeed": 60}
    speed = AccountBox(Panel()).inputs["move.walkspeed"]
    assert speed.value() == 60.0 and speed.decimals() > 0
