"""B10: the shortest order for a batch of errands by measured legs (look-only)."""
import ast
import functools
import itertools
import random
import re
from pathlib import Path
from types import SimpleNamespace

import hivemind
from hivemind.brain import travelplan as tp

REPO = Path(hivemind.__file__).resolve().parents[2]
RUN_FARM = REPO / "scripts" / "run_farm.py"

# A small hand-made graph: a and c are close to each other, b is far.
SMALL = {
    ("hive", "a"): 10, ("hive", "b"): 50, ("hive", "c"): 12,
    ("a", "hive"): 10, ("b", "hive"): 50, ("c", "hive"): 12,
    ("a", "b"): 45, ("b", "a"): 45, ("a", "c"): 3, ("c", "a"): 3,
    ("b", "c"): 44, ("c", "b"): 44,
}


def leg_of(table):
    return lambda x, y: table.get((x, y))


def brute(start, stops, table):
    best = None
    for order in itertools.permutations(stops):
        places = [start, *order, start]
        t = sum(table[(x, y)] for x, y in zip(places, places[1:]))
        best = t if best is None or t < best else best
    return best


def test_the_exact_search_finds_the_best_order_on_a_small_graph():
    best = tp.best_order("hive", ["b", "a", "c"], leg_of(SMALL))
    assert best.total == brute("hive", ["b", "a", "c"], SMALL) == 10 + 3 + 44 + 50
    assert best.places[0] == best.places[-1] == "hive"
    assert sorted(best.stops) == ["a", "b", "c"]


def test_a_saving_is_said_against_the_planned_order():
    v = tp.judge("hive", ["a", "b", "c"], leg_of(SMALL))
    assert v.planned.total == 10 + 45 + 44 + 12
    assert v.saving == v.planned.total - v.best.total == 4
    line = tp.line(v)
    assert line.startswith("route would: hive → ")
    assert f"{v.best.total:.0f} s, saves ~4 s against the planned order (111 s)" in line


def test_nine_stops_take_greedy_and_two_opt_a_valid_order_no_worse_than_given():
    rng = random.Random(7)
    places = ["hive"] + [f"p{i}" for i in range(9)]
    xy = {p: (rng.uniform(0, 100), rng.uniform(0, 100)) for p in places}
    table = {(x, y): ((xy[x][0] - xy[y][0]) ** 2 + (xy[x][1] - xy[y][1]) ** 2) ** 0.5
             for x in places for y in places if x != y}
    given = places[1:]
    assert len(given) > tp.EXACT_MAX_STOPS
    best = tp.best_order("hive", given, leg_of(table))
    assert sorted(best.stops) == sorted(given) and len(best.stops) == 9
    assert best.total <= tp.tour("hive", given, leg_of(table)).total + 1e-9
    v = tp.judge("hive", given, leg_of(table))
    assert v.saving is not None and v.saving >= 0


def test_greedy_never_beats_itself_into_something_worse_than_a_good_given_order():
    # the given order is already optimal on a line; greedy must not lose it
    table = {}
    pts = {"hive": 0, **{f"p{i}": i + 1 for i in range(9)}}
    for x in pts:
        for y in pts:
            if x != y:
                table[(x, y)] = abs(pts[x] - pts[y])
    given = [f"p{i}" for i in range(9)]
    best = tp.best_order("hive", given, leg_of(table))
    assert best.total == tp.tour("hive", given, leg_of(table)).total == 18


def test_an_unknown_leg_is_unknown_and_no_saving_is_claimed():
    table = dict(SMALL)
    del table[("a", "b")]
    v = tp.judge("hive", ["a", "b", "c"], leg_of(table))
    assert v.planned.total is None
    assert v.saving is None
    line = tp.line(v)
    assert line == "route would: can't judge — not measured: a → b"
    assert "saves" not in line


def test_a_best_order_only_ever_uses_measured_legs():
    table = dict(SMALL)
    del table[("a", "c")]          # the best order's shortcut is not measured
    best = tp.best_order("hive", ["a", "b", "c"], leg_of(table))
    assert best.total is not None and not best.unknown
    assert ("a", "c") not in [(leg.start, leg.end) for leg in best.legs]


def test_equal_totals_keep_the_planned_order():
    star = {}
    for p, s in (("a", 10), ("b", 20), ("c", 30)):
        star[("hive", p)], star[(p, "hive")] = s, 9
    for x in "abc":
        for y in "abc":
            if x != y:
                star[(x, y)] = 9 + star[("hive", y)]       # via the hive
    v = tp.judge("hive", ["c", "a", "b"], leg_of(star))
    assert v.saving == 0.0
    assert tp.line(v).startswith("route would: keep the planned order (best measured): "
                                 "hive → c → a → b → hive, ")


def test_a_single_stop_says_nothing():
    v = tp.judge("hive", ["a"], leg_of(SMALL))
    assert tp.line(v) is None
    assert tp.line(tp.judge("hive", [], leg_of(SMALL))) is None


def _edge(name, start, end, via=""):
    return SimpleNamespace(name=name, start=start, end=end, via=via)


EDGES = [
    _edge("natro_out_clock", "hive", "clock"),
    _edge("natro_out_clock_via_red_cannon", "hive", "clock", "red_cannon"),
    _edge("natro_out_honey", "hive", "honey"),
    _edge("natro_back_honey", "honey", "hive"),
]


def test_measured_leg_picks_the_cheapest_measured_way_and_names_it():
    med = {"natro_out_clock": 40.0, "natro_out_clock_via_red_cannon": 18.0,
           "natro_out_honey": 20.0, "natro_back_honey": 25.0}.get
    assert tp.measured_leg("hive", "clock", EDGES, med) == (18.0, "the red cannon")
    assert tp.measured_leg("honey", "hive", EDGES, med, respawn_s=9.0) == (9.0, tp.RESPAWN)
    assert tp.measured_leg("honey", "hive", EDGES, med) == (25.0, "the walk")
    # no route between two places: via the hive, the chain's way today
    assert tp.measured_leg("honey", "clock", EDGES, med, respawn_s=9.0) == (
        27.0, "a respawn home and the red cannon out")


def test_measured_leg_unmeasured_is_unknown():
    med = {}.get
    assert tp.measured_leg("hive", "clock", EDGES, med) == (None, "")
    assert tp.measured_leg("clock", "honey", EDGES, med, respawn_s=9.0) == (None, "")


def test_the_cheapest_way_is_reported_per_leg():
    med = {"natro_out_clock": 40.0, "natro_out_clock_via_red_cannon": 18.0,
           "natro_out_honey": 20.0}.get
    v = tp.judge("hive", ["clock", "honey"],
                 lambda a, b: tp.measured_leg(a, b, EDGES, med, respawn_s=9.0))
    line = tp.line(v)
    assert "hive → clock by the red cannon 18 s" in line
    assert "honey → hive by a respawn 9 s" in line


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
    assert re.search(r"^B10_LIVE = False\b", src, re.M)
    look = _function("b10_look")
    called = {n.func.id if isinstance(n.func, ast.Name) else n.func.attr
              for n in ast.walk(look) if isinstance(n, ast.Call)
              and isinstance(n.func, (ast.Name, ast.Attribute))}
    # nothing that walks, presses, uses or reorders
    for banned in ("run", "run_errand", "use_a_place", "respawn_home", "press",
                   "tap", "key", "errand_choice", "plan_the_errands", "sort",
                   "reverse", "insert", "pop", "remove", "spent"):
        assert banned not in called, banned
    # nothing it touches is assigned outside its own locals
    for node in ast.walk(look):
        if isinstance(node, (ast.Global, ast.Nonlocal)):
            raise AssertionError("b10_look rebinds an outer name")
        if isinstance(node, (ast.Assign, ast.AugAssign)):
            for t in (node.targets if isinstance(node, ast.Assign) else [node.target]):
                assert not isinstance(t, (ast.Subscript, ast.Attribute)), ast.unparse(t)
    # the hook sits at the chain's first place, only when not live, cannot raise
    use = _function("use_a_place")
    hooks = [n for n in ast.walk(use) if isinstance(n, ast.If)
             and "B10_LIVE" in ast.unparse(n.test)]
    assert len(hooks) == 1
    hook = hooks[0]
    assert ast.unparse(hook.test) == "not B10_LIVE"
    assert isinstance(hook.body[0], ast.Try)
    assert ast.unparse(hook.body[0].body[0]) == "b10_look()"
    assert any(h.type is not None and ast.unparse(h.type) == "Exception"
               for h in hook.body[0].handlers)
    outer = next(n for n in ast.walk(use) if isinstance(n, ast.If) and hook in n.body)
    assert ast.unparse(outer.test) == "only is None and (not visited)"
