"""B1 (STATUS 2026-12-15 01:00): the leftover bee menu pages counted at start-up.

Windows runs 13 to 15: run 13 pictured 12 pages and its process ended 2 s
later. Runs 14 and 15 should have counted them and did not, because the step
sat only in `bees_due`, which is asked after a convert on the pad, and both
runs missed their walk home. So the step runs once at start-up as well, and
the run's end waits a bounded time for a count still going.
"""
import pathlib
import threading

import hivemind
from hivemind.act import beemenu as menu

ROOT = pathlib.Path(hivemind.__file__).resolve().parents[2]
FARM = (ROOT / "scripts" / "run_farm.py").read_text(encoding="utf-8")


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        self.now += 7.0
        return self.now


def test_no_thread_or_a_finished_one_is_no_wait_and_no_line():
    assert menu.wait_for_count(None) is None
    done = threading.Thread(target=lambda: None)
    done.start()
    done.join()
    assert menu.wait_for_count(done) is None


def test_a_count_that_finishes_in_time_says_nothing():
    gate = threading.Event()
    going = threading.Thread(target=gate.wait, daemon=True)
    going.start()
    threading.Timer(0.05, gate.set).start()
    assert menu.wait_for_count(going, at_most=5.0) is None
    assert not going.is_alive()


def test_a_count_that_outlasts_the_wait_says_one_line_and_is_left_running():
    gate = threading.Event()
    going = threading.Thread(target=gate.wait, daemon=True)
    going.start()
    try:
        said = menu.wait_for_count(going, at_most=0.05, clock=Clock())
        assert said == ("bee menu: gave up waiting for the count after 7s at the run's "
                        "end; the pages are kept and the next run counts them")
        assert going.is_alive()
    finally:
        gate.set()
        going.join(2.0)


def test_the_wait_is_short():
    assert 0 < menu.COUNT_WAIT_SECONDS <= 20.0


def test_the_leftover_count_runs_at_start_up_before_the_farming_begins():
    start = FARM.index("count_leftover_bees()\n        except Exception as exc:")
    assert FARM.index("def judge_the_bees(") < start < FARM.index("report = loop.run(")
    # only when the owner wants the bee menu read
    assert 'if bool(settings.bool("hive.read_bees")):\n                count_leftover_bees()' in FARM


def test_the_pad_step_still_asks_and_the_step_is_once_a_process():
    due = FARM[FARM.index("def bees_due()"):FARM.index("def read_the_bees()")]
    assert "if count_leftover_bees():\n                return False" in due
    step = FARM[FARM.index("def count_leftover_bees()"):FARM.index("def bees_due()")]
    assert step.index('if bees_read.get("kept_tried"):') < step.index("left_uncounted(")
    assert "left.header_only = not model.available()" in step
    # one place reads the leftover pages
    assert FARM.count("beemenu_mod.left_uncounted(") == 1


def test_the_end_waits_for_the_count_but_not_when_a_person_took_over():
    after = FARM[FARM.index("report = loop.run("):FARM.index("stallwatch.disarm()")]
    assert ("if not inp.stale:\n            gave_up = beemenu_mod.wait_for_count("
            'bees_read.get("thread"))') in after
    # both counts keep their thread where the end can find it
    assert FARM.count('bees_read["thread"] = threading.Thread(') == 2
    assert FARM.count('name="hivemind-bee-count"') == 2
