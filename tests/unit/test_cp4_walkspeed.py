"""CP4 (ROADMAP): the walking speed is measured again at each new hive claim
and after a bought speed item, not only weekly -- built look-only."""
import ast
import re
from pathlib import Path

import pytest

import hivemind
from hivemind.brain import walkspeedrule as wr

REPO = Path(hivemind.__file__).resolve().parents[2]
RUN_FARM = REPO / "scripts" / "run_farm.py"
DAY = 86400.0
NOW = 1_800_000_000.0
LAST = {"studs_per_s": 31.4, "at": NOW - 2 * DAY, "why": "both ways"}


# ---- the rule ---------------------------------------------------------------

@pytest.mark.parametrize("last", [None, {}, {"at": 0}, {"at": "bad"}, "not a dict"])
def test_never_measured_is_due(last):
    assert wr.walkspeed_due(last, NOW, claimed_since=False) == (True, "never measured")


def test_a_claim_since_is_due():
    assert wr.walkspeed_due(LAST, NOW, claimed_since=True) == (
        True, "a new hive claim since the last measure")


def test_a_speed_item_since_is_due_and_named_before_the_claim():
    assert wr.walkspeed_due(LAST, NOW, claimed_since=False, speed_item_since=True) == (
        True, "a speed item bought since the last measure")
    assert wr.walkspeed_due(LAST, NOW, claimed_since=True, speed_item_since=True)[1] == (
        "a speed item bought since the last measure")


def test_nothing_new_inside_the_week_is_not_due():
    assert wr.walkspeed_due(LAST, NOW, claimed_since=False) == (False, "")


def test_the_seven_day_boundary():
    at = NOW - 7 * DAY
    assert wr.walkspeed_due({"at": at}, NOW, claimed_since=False) == (
        True, "7 days since the last measure")
    assert wr.walkspeed_due({"at": at + 1}, NOW, claimed_since=False) == (False, "")


def test_the_reasons_are_plain_words():
    for why in (wr.NEVER, wr.CLAIM, wr.SPEED_ITEM, wr.WEEK):
        assert why.isascii() and re.fullmatch(r"[a-z0-9 ]+", why), why
        assert "_" not in why and why == why.strip()


def test_speed_items_come_from_the_shipped_gear_data():
    import yaml
    body = yaml.safe_load((REPO / "data" / "knowledge" / "gear_prices.yaml")
                          .read_text(encoding="utf-8"))
    labels = wr.speed_item_labels(body["gear"])
    assert "hiking boots" in labels and "beekeeper's boots" in labels
    assert "basic boots" not in labels and "belt pocket" not in labels
    assert wr.speed_item_labels(None) == set() and wr.speed_item_labels("x") == set()


def test_a_speed_item_bought_since_reads_only_ok_rows_after_the_measure():
    labels = {"hiking boots"}
    since = NOW - DAY
    rows = [{"at": NOW, "item": "Hiking Boots", "ok": False},
            {"at": NOW - 2 * DAY, "item": "Hiking Boots", "ok": True},
            {"at": NOW, "item": "Gumdrops", "ok": True}, "bad", {"at": "x", "ok": True}]
    assert not wr.speed_item_bought_since(rows, since, labels)
    rows.append({"at": NOW, "item": "Hiking Boots", "ok": True})
    assert wr.speed_item_bought_since(rows, since, labels)
    assert wr.speed_item_bought_since(rows[1:2], None, labels)
    assert not wr.speed_item_bought_since(rows, since, set())
    assert not wr.speed_item_bought_since(None, since, labels)


def test_cp4_look_says_would_and_changes_nothing_when_not_live():
    assert wr.cp4_look(LAST, NOW, claimed_since=False) == (False, "")
    go, line = wr.cp4_look(LAST, NOW, claimed_since=True)
    assert go is False
    assert line == ("walkspeed: would re-measure: a new hive claim since the last "
                    "measure (CP4 look-only)")
    go, line = wr.cp4_look(LAST, NOW, claimed_since=True, live=True)
    assert go is True and "would" not in line


# ---- the hook in run_farm ---------------------------------------------------

def _hook(live=False):
    """run_farm's `cp4_walkspeed_look`, read from the source (it is a script)."""
    farm = RUN_FARM.read_text(encoding="utf-8")
    start = farm.index("def cp4_walkspeed_look(")
    src = farm[start:farm.index("\ndef ", start + 1)]
    ns = {"CP4_LIVE": live, "WALKSPEED_AGAIN_S": 7 * DAY}
    exec(src, ns)
    return ns["cp4_walkspeed_look"]


def _gate(look, saved, *, purchases=list, gear=dict):
    """measure_row_speed's shape: the measure runs only when the hook says so."""
    said, measured = [], []
    if look(saved, NOW, claimed_since=True, purchases=purchases, gear=gear,
            say=said.append):
        measured.append(True)
    return said, measured


def test_run_farm_ships_cp4_off():
    assert re.search(r"^CP4_LIVE = False\b", RUN_FARM.read_text(encoding="utf-8"), re.M)


def test_look_only_logs_the_would_line_and_does_not_measure():
    said, measured = _gate(_hook(), LAST)
    assert measured == []
    assert said == ["    walkspeed: would re-measure: a new hive claim since the last "
                    "measure (CP4 look-only)"]


def test_look_only_names_a_bought_speed_item():
    rows = [{"at": NOW - DAY, "item": "Hiking Boots", "ok": True}]
    gear = {"hiking_boots": {"label": "Hiking Boots", "what": "movespeed and jump"}}
    said, measured = _gate(_hook(), LAST, purchases=lambda: rows, gear=lambda: gear)
    assert measured == [] and "a speed item bought since the last measure" in said[0]


def test_live_would_measure():
    said, measured = _gate(_hook(live=True), LAST)
    assert measured == [True] and "re-measuring" in said[0]


def test_the_hook_never_raises_into_the_run():
    def broken():
        raise RuntimeError("no file")
    said, measured = _gate(_hook(), LAST, purchases=broken, gear=broken)
    assert measured == [] and "would re-measure" in said[0]

    def bad_say(line):
        raise RuntimeError("closed")
    assert _hook()(LAST, NOW, claimed_since=True, purchases=list, gear=dict,
                   say=bad_say) is False


def test_measure_row_speed_returns_before_measuring_unless_the_hook_says_go():
    tree = ast.parse(RUN_FARM.read_text(encoding="utf-8"))
    fn = next(n for n in ast.walk(tree)
              if isinstance(n, ast.FunctionDef) and n.name == "measure_row_speed")
    src = ast.unparse(fn)
    hook = src.index("if not cp4_walkspeed_look(")
    assert src.index("WALKSPEED_AGAIN_S") < hook < src.index("hive_mod.measure_walkspeed(")
    assert "return" in src[hook:src.index("hive_mod.measure_walkspeed(")]
