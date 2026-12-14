"""N7 (STATUS 2026-12-14 22:30): the capture's frame rate IN THE FIELD.

A Windows PC's start screen said "276 frames a second (17 of them new
pictures)". Whether 17 is a still screen or a slow game is only known with
the scene moving, so `--frame-rate-in-field` says the same measurement once,
on its own thread, while the second pattern pass walks.
"""
import inspect
import pathlib

import hivemind
from hivemind.brain import farm
from hivemind.telemetry import framerate

ROOT = pathlib.Path(hivemind.__file__).resolve().parents[2]
FARM = (ROOT / "scripts" / "run_farm.py").read_text(encoding="utf-8")


def test_the_field_line_warns_by_the_new_pictures_not_the_grabs():
    # 276 grabs a second, 17 new: fine at a still start screen, slow in a field
    slow = framerate.field_line(framerate.Rate(grabs=828, fresh=51, seconds=3.0))
    assert slow.startswith("capture in the field, the pattern walking: 276 frames "
                           "a second over 3 s (17 of them new pictures)")
    assert "under 30 new pictures a second with the scene moving" in slow
    assert "drift" not in framerate.line(framerate.Rate(828, 51, 3.0))


def test_the_field_line_is_quiet_at_thirty_new_pictures_and_over():
    assert "under" not in framerate.field_line(framerate.Rate(600, 90, 3.0))
    assert "under" in framerate.field_line(framerate.Rate(600, 89, 3.0))


def test_the_field_line_with_no_frame_says_not_measured():
    said = framerate.field_line(framerate.Rate(0, 0, 3.0))
    assert "was not measured" in said and "in the field" in said


def test_the_loop_calls_the_hook_once_and_a_raise_does_not_end_the_gather():
    src = inspect.getsource(farm.FarmLoop)
    at = src.index("hook, self.after_first_pass = self.after_first_pass, None")
    block = src[at:at + 400]
    # cleared BEFORE it is called, so a hook that raises is not called again
    assert block.index("None") < block.index("hook()")
    assert "try:" in block and "except Exception" in block
    assert "after_first_pass=None" in inspect.getsource(farm.FarmLoop.__init__)
    # and it sits right after the pass is counted, before the next one walks
    assert src.index("cycle.pattern_passes += 1") < at


def test_the_flag_is_off_by_default_and_the_look_is_on_its_own_thread():
    assert '"--frame-rate-in-field", action="store_true"' in FARM
    at = FARM.index("if args.frame_rate_in_field:")
    block = FARM[at:at + 1200]
    assert "threading.Thread(target=look" in block and "daemon=True" in block
    assert "field_line(measure(cap.capture))" in block
    assert 'extra["after_first_pass"]' in block
    # look-only: nothing in it presses or moves
    for word in ("inp.", "press", "click", "hold"):
        assert word not in block
