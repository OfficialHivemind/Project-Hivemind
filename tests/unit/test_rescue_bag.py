"""A stranded rescue acts on the bar when the counter did not read
(scripts/run_farm.rescue_bag)."""
import sys
from pathlib import Path
from types import SimpleNamespace as R

import hivemind

sys.path.insert(0, str(Path(hivemind.__file__).resolve().parents[2] / "scripts"))
import run_farm  # noqa: E402


def test_a_read_counter_is_the_bag():
    assert run_farm.rescue_bag(R(value=12_849_984, capacity=13_107_071, bar_fill=0.98)) == 12_849_984


def test_an_unread_counter_with_a_full_bar_is_still_a_bag():
    assert run_farm.rescue_bag(R(value=None, capacity=None, bar_fill=1.0)) == 40_000
    assert run_farm.rescue_bag(R(value=None, capacity=13_107_071, bar_fill=1.0)) == 13_107_071


def test_an_empty_bar_or_no_reading_is_no_bag():
    assert run_farm.rescue_bag(R(value=None, capacity=None, bar_fill=0.01)) == 0
    assert run_farm.rescue_bag(R(value=None, capacity=None, bar_fill=None)) == 0
    assert run_farm.rescue_bag(None) == 0
