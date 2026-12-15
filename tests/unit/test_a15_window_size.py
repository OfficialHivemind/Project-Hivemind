"""ROADMAP A15: the game window changing size mid-run is a pause, not quietly
wrong screen reads (brain/controls.FocusGuard checks + window_size_check)."""
from pathlib import Path

import hivemind
from hivemind.brain.controls import Controls, FocusGuard, window_size_check

FARM = (Path(hivemind.__file__).resolve().parents[2] / "scripts" / "run_farm.py").read_text(
    encoding="utf-8")


def _guard(size, front=lambda: True):
    said = []
    controls = Controls()
    box = {"size": size}
    guard = FocusGuard(controls, front, lambda m, warn=False: said.append(m),
                       checks=[window_size_check(lambda: box["size"], (1920, 1080))])
    return guard, controls, box, said


def test_the_right_size_is_no_pause():
    guard, controls, _box, said = _guard((1920, 1080))
    guard.tick()
    assert not controls.paused and said == []


def test_a_maximised_window_pauses_and_says_its_size_and_how_it_comes_back():
    guard, controls, _box, said = _guard((1920, 1009))
    guard.tick()
    assert controls.paused and guard.pauses == 1
    assert said[0].startswith("paused: the game's window is 1920x1009, not the 1920x1080")
    assert "it carries on by itself when it is 1920x1080 again" in said[0]
    assert "click its window" not in said[0]


def test_it_resumes_once_the_size_is_back_and_pauses_once_while_it_is_wrong():
    guard, controls, box, said = _guard((2560, 1440))
    guard.tick()
    guard.tick()
    assert guard.pauses == 1
    box["size"] = (1920, 1080)
    guard.tick()
    assert not controls.paused
    assert said[-1] == "Roblox is in front again -- resuming"


def test_no_window_is_left_to_the_focus_check():
    guard, controls, _box, said = _guard(None)
    guard.tick()
    assert not controls.paused and said == []


def test_out_of_front_the_focus_reason_wins():
    guard, controls, _box, said = _guard((1280, 720), front=lambda: False)
    guard.tick()
    assert controls.paused
    assert said[0].startswith("paused: Roblox is not the window in front")


def test_a_check_that_raises_never_ends_the_run():
    said = []
    controls = Controls()

    def broken():
        raise OSError("user32 gone")
    guard = FocusGuard(controls, lambda: True, lambda m, warn=False: said.append(m),
                       checks=[broken])
    guard.tick()
    assert not controls.paused and said == []


def test_a_pause_the_owner_took_over_is_not_resumed_by_the_size_coming_back():
    guard, controls, box, said = _guard((1920, 1009))
    guard.tick()
    from hivemind.brain.controls import Action, Command
    controls.handle(Command(action=Action.RESUME, reason="owner"))
    controls.handle(Command(action=Action.PAUSE, reason="owner"))
    box["size"] = (1920, 1080)
    guard.tick()
    assert controls.paused
    assert "leaving them as the owner set them" in said[-1]


def test_run_farm_gives_the_focus_guard_the_size_check():
    at = FARM.index("focus_guard = FocusGuard(controls, ready.session.game_focused")
    assert "checks=size_checks" in FARM[at:at + 200]
    assert "window_size_check(" in FARM[FARM.index("size_checks = []"):at]
