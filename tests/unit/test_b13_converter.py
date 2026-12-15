"""B13: Micro-Converters spent where they save the most time (look-only)."""
import ast
import functools
import re
from pathlib import Path

import pytest

import hivemind
from hivemind.brain import converteruse as cu

REPO = Path(hivemind.__file__).resolve().parents[2]
RUN_FARM = REPO / "scripts" / "run_farm.py"

CLEAR = dict(round_trip_s=89.0, micro_s=15.0, honey_per_s=42_000.0, held=9)


def test_a_clear_case_recommends_with_the_seconds_and_honey():
    v = cu.judge(**CLEAR)
    assert v.use
    assert v.saved_s == pytest.approx(74.0)
    assert v.honey == pytest.approx(74.0 * 42_000.0)
    line = cu.line(v)
    assert line == ("converter would: use a Micro-Converter here, saves ~74 s "
                    "(~3.1M honey); 9 held, 3 kept for rescues")


@pytest.mark.parametrize("unknown, named", [
    ("round_trip_s", "the walk home and back"),
    ("micro_s", "a Micro-Converter's own time"),
    ("honey_per_s", "this field's honey rate"),
    ("held", "how many Micro-Converters are held"),
])
def test_an_unknown_input_never_recommends_and_is_named(unknown, named):
    v = cu.judge(**{**CLEAR, unknown: None})
    assert not v.use
    assert named in v.why
    assert cu.line(v).startswith("converter would: not — not measured: ")


@pytest.mark.parametrize("held", [0, 1, 2, cu.RESCUE_RESERVE])
def test_never_at_or_under_the_rescue_reserve(held):
    v = cu.judge(**{**CLEAR, "held": held})
    assert not v.use
    assert "kept for rescues" in v.why


def test_never_for_a_saving_under_the_minimum():
    v = cu.judge(**{**CLEAR, "round_trip_s": 15.0 + cu.MIN_SAVING_S - 1})
    assert not v.use and "under the" in v.why
    assert cu.judge(**{**CLEAR, "round_trip_s": 10.0}).use is False   # negative saving


def test_a_field_earning_nothing_never_recommends():
    assert cu.judge(**{**CLEAR, "honey_per_s": 0.0}).use is False


def test_micro_seconds_reads_only_measured_uses():
    assert cu.micro_seconds([]) is None
    assert cu.micro_seconds([{"ratio": 1.1}, {"took_s": None}]) is None
    assert cu.micro_seconds([{"took_s": 12.0}, {"took_s": 18.0}, {"x": 1}, "bad"]) == 15.0


@functools.lru_cache(maxsize=1)
def _tree():
    return ast.parse(RUN_FARM.read_text(encoding="utf-8"))


def _function(name):
    for node in ast.walk(_tree()):
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return node
    raise AssertionError(f"{name} not found in run_farm.py")


def test_run_farm_wiring_is_look_only():
    src = RUN_FARM.read_text(encoding="utf-8")
    assert re.search(r"^B13_LIVE = False\b", src, re.M)
    look = _function("b13_look")
    called = {n.func.id if isinstance(n.func, ast.Name) else n.func.attr
              for n in ast.walk(look) if isinstance(n, ast.Call)
              and isinstance(n.func, (ast.Name, ast.Attribute))}
    # nothing that presses, uses or spends an item
    for banned in ("micro_rescue", "micro_convert", "hotbar_press", "press",
                   "spent", "routine_use", "use_item", "micro_note", "tap", "key"):
        assert banned not in called, banned
    # the hook runs first in micro_convert, only when not live, and cannot raise
    convert = _function("micro_convert")
    first = convert.body[1] if isinstance(convert.body[0], ast.Expr) else convert.body[0]
    assert isinstance(first, ast.If) and "B13_LIVE" in ast.unparse(first.test)
    assert isinstance(first.body[0], ast.Try)
    assert "b13_look(reading)" in ast.unparse(first.body[0])
    assert any(h.type is not None and ast.unparse(h.type) == "Exception"
               for h in first.body[0].handlers)
