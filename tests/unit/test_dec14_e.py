"""AE one hive colour rule; AF the private-server line; AG the capture's
frame rate (ROADMAP 18c CP3, CS3, CS4: all look-only)."""
import inspect
import json
import pathlib
import sys

import numpy as np

import hivemind
from hivemind.brain import plan, progression
from hivemind.cli import doctor
from hivemind.platform import lastserver
from hivemind.telemetry import framerate

REPO = pathlib.Path(hivemind.__file__).resolve().parents[2]
FARM = (REPO / "scripts/run_farm.py").read_text(encoding="utf-8")


# ---- AE ---------------------------------------------------------------------

class Settings:
    def __init__(self, hive=""):
        self.hive = hive

    def get(self, key, default=None):
        return self.hive if key == "progression.hive" else default


def hive(tmp_path, **bees):
    (tmp_path / "bees.json").write_text(json.dumps({"total": sum(bees.values()), "bees": bees}),
                                        encoding="utf-8")
    return tmp_path


def not_sure(monkeypatch):
    monkeypatch.setattr(progression, "hive_colour", lambda settings: None)
    return Settings("")


def test_a_blue_hive(tmp_path, monkeypatch):
    line = progression.hive_colour_would(not_sure(monkeypatch),
                                         hive(tmp_path, bumble=6, cool=3, rage=2, basic=4))
    assert line.startswith("hive colour would: blue (2 red, 9 blue, 4 white bees)"), line
    assert "nothing is changed" in line


def test_a_red_hive(tmp_path, monkeypatch):
    line = progression.hive_colour_would(not_sure(monkeypatch),
                                         hive(tmp_path, rage=7, bumble=1, basic=2))
    assert line.startswith("hive colour would: red (7 red, 1 blue, 2 white bees)"), line


def test_a_white_hive(tmp_path, monkeypatch):
    line = progression.hive_colour_would(not_sure(monkeypatch),
                                         hive(tmp_path, basic=9, rage=2, bumble=3))
    assert line.startswith("hive colour would: white (2 red, 3 blue, 9 white bees)"), line


def test_a_tie_names_no_colour(tmp_path, monkeypatch):
    line = progression.hive_colour_would(not_sure(monkeypatch),
                                         hive(tmp_path, rage=5, bumble=5, basic=2))
    assert line.startswith("hive colour would: not clear (5 red, 5 blue, 2 white bees)"), line


def test_it_is_plans_answer_every_time(tmp_path, monkeypatch):
    settings = not_sure(monkeypatch)
    for bees in ({"bumble": 3, "rage": 3, "basic": 4}, {"cool": 1}, {"basic": 5, "rage": 5}):
        root = hive(tmp_path, **bees)
        colour, said = plan.hive_colour(root)
        line = progression.hive_colour_would(settings, root)
        assert said in line
        assert line.startswith(f"hive colour would: {colour or 'not clear'} (")
    # one derivation: progression counts nothing itself any more
    src = inspect.getsource(progression.hive_colour_would)
    assert "from .plan import hive_colour" in src and "types" not in src
    assert not hasattr(progression, "colour_counts")


def test_silent_before_the_menu_is_read_and_once_a_colour_is_set(tmp_path, monkeypatch):
    for colour in progression.HIVES:
        assert progression.hive_colour_would(Settings(colour), hive(tmp_path, cool=9)) == ""
    empty = tmp_path / "none"
    empty.mkdir()
    assert progression.hive_colour_would(not_sure(monkeypatch), empty) == ""


def test_it_changes_no_plan():
    at = FARM.index("progression_mod.hive_colour_would(")
    block = FARM[at - 120:at + 300]
    assert "if would:" in block and 'print(f"  {would}"' in block
    assert "colour =" not in block


# ---- AF ---------------------------------------------------------------------

def test_the_line_names_the_public_choice():
    assert lastserver.NEEDS_YOUR_OWN == ("this needs a Bee Swarm private server of your own; "
                                         "without one pick 'a public server'")
    assert lastserver.PUBLIC in lastserver.JOIN_CHOICES


def checks_for(monkeypatch, join, windows, picked=True):
    from hivemind.world import settings as settings_mod
    monkeypatch.setattr(doctor, "WINDOWS", windows)
    # CS3 (15 Dec): was server.join chosen in the user's own file? Not this PC's.
    monkeypatch.setattr(settings_mod, "stored_keys",
                        lambda path=None: frozenset({"server.join"} if picked else ()))
    real = settings_mod.Settings.get
    monkeypatch.setattr(settings_mod.Settings, "get",
                        lambda self, key, default=None:
                        join if key == "server.join" else real(self, key, default))
    return next(c for c in doctor.state() if c.name == "which server it joins")


def test_the_linux_doctor_says_it_for_my_private_server(monkeypatch):
    check = checks_for(monkeypatch, lastserver.MY_SERVER, windows=False)
    assert check.status == doctor.OK
    assert check.detail == f"my private server — {lastserver.NEEDS_YOUR_OWN}"


def test_not_on_windows_and_not_for_another_choice(monkeypatch):
    assert checks_for(monkeypatch, lastserver.MY_SERVER, windows=True).detail == "my private server"
    assert checks_for(monkeypatch, lastserver.PUBLIC, windows=False).detail == "a public server"


def test_the_start_says_it_on_linux_only():
    at = FARM.index("lastserver.NEEDS_YOUR_OWN")
    assert 'elif os.name != "nt":' in FARM[at - 250:at]


# ---- AG ---------------------------------------------------------------------

class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


def camera(clock, cost, changes_every=1):
    count = {"n": 0}

    def grab():
        clock.now += cost
        count["n"] += 1
        return np.full((64, 64, 3), (count["n"] // changes_every) % 250, np.uint8)
    return grab


def test_a_fast_capture_is_said_plainly():
    clock = Clock()
    rate = framerate.measure(camera(clock, 1 / 60), clock=clock)
    assert 58 <= rate.fps <= 61 and rate.fresh == rate.grabs
    line = framerate.line(rate)
    assert line.startswith("capture: 60 frames a second over 3 s") and "drift" not in line


def test_a_slow_capture_warns_about_timed_walks():
    clock = Clock()
    line = framerate.line(framerate.measure(camera(clock, 1 / 20), clock=clock))
    assert line.startswith("capture: 20 frames a second over 3 s")
    assert line.endswith("walks are timed and were measured at 240: expect drift")


def test_thirty_is_not_slow_and_a_still_screen_is_not_a_slow_pc():
    assert "drift" not in framerate.line(framerate.Rate(90, 90, 3.0))
    assert "drift" in framerate.line(framerate.Rate(89, 89, 3.0))
    clock = Clock()
    rate = framerate.measure(camera(clock, 1 / 60, changes_every=10_000), clock=clock)
    assert rate.fresh == 1 and "drift" not in framerate.line(rate)


def test_no_frames_and_a_raising_capture_end_and_say_so():
    clock = Clock()

    def nothing():
        clock.now += 0.5
        return None
    assert "was not measured" in framerate.line(framerate.measure(nothing, clock=clock))

    def boom():
        clock.now += 0.5
        raise OSError("no window")
    assert framerate.measure(boom, clock=clock).grabs == 0
    stuck = Clock()                                # a clock that never moves
    assert framerate.measure(lambda: None, clock=stuck).grabs == 0


def test_the_start_measures_it_once_and_changes_no_walk():
    at = FARM.index("framerate.line(framerate.measure(cap.capture))")
    block = FARM[at - 200:at + 200]
    assert "try:" in block and "except Exception" in block
    assert FARM.count("framerate.") == 2
    assert "import" not in inspect.getsource(framerate).split('"""')[2].replace(
        "from __future__ import annotations", "").replace("import time", "").replace(
        "from dataclasses import dataclass", "")
