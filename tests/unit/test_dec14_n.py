"""A count that was not read is not a zero (BF), and a bar at 100% under
illegible digits ends the pass (BG)."""
import json
import pathlib

import hivemind
from hivemind.act import inventory
from hivemind.brain import buyer
from hivemind.brain.farm import Read, Reading, full_mid_pass
from tests.unit.test_buyer import Spend, diamond_mask, plan

REPO = pathlib.Path(hivemind.__file__).resolve().parents[2]


def body(items, complete=True, unsure=None, seen=()):
    return {"read_at": 1.0, "items": {k: {"count": v, "label": k} for k, v in items.items()},
            "complete": complete, "unsure": unsure or {}, "seen": list(seen)}


# ---- BF: act/inventory ---------------------------------------------------------

def test_the_kinds_of_unknown_are_told_apart(tmp_path):
    path = tmp_path / "inventory.json"
    assert inventory.held_or_unknown(path, "paper_planter") == (None, inventory.NOT_READ)
    path.write_text("{ not json", encoding="utf-8")
    assert inventory.held_or_unknown(path, "paper_planter") == (None, inventory.NOT_PARSED)
    path.write_text(json.dumps([1, 2]), encoding="utf-8")
    assert inventory.held_or_unknown(path, "paper_planter") == (None, inventory.NOT_PARSED)
    path.write_text(json.dumps(body({"tickets": 40, "paper_planter": 3})), encoding="utf-8")
    assert inventory.held_or_unknown(path, "paper_planter") == (3, "")


def test_no_row_is_zero_only_after_a_read_to_the_end():
    assert inventory.counted(body({"tickets": 40}), "paper_planter") == (0, "")
    assert inventory.counted(body({"tickets": 40}, complete=False), "paper_planter") == (
        None, inventory.NOT_TO_THE_END)
    assert inventory.counted(body({"tickets": 40}, unsure={"paper_planter": [3, 8]}),
                             "paper_planter") == (None, inventory.NOT_SURE)
    assert inventory.counted(body({"tickets": 40}, seen=["paper_planter"]),
                             "paper_planter") == (None, inventory.NOT_SURE)
    assert inventory.counted(body({"tickets": 0}), "tickets") == (0, "")       # a counted 0


def test_what_write_stores_for_a_read_that_stopped_short(tmp_path):
    """BH, measured on the writer itself: a partial read writes a partial
    dict, and a complete one writes 0 only for `zero_unseen`."""
    path = tmp_path / "inventory.json"
    short = inventory.InventoryRead(ok=True, counts={"tickets": 40}, complete=False)
    inventory.write(path, short, {}, zero_unseen=("whirligig",))
    wrote = json.loads(path.read_text(encoding="utf-8"))
    assert set(wrote["items"]) == {"tickets"} and wrote["complete"] is False
    assert inventory.held_or_unknown(path, "whirligig") == (None, inventory.NOT_TO_THE_END)
    whole = inventory.InventoryRead(ok=True, counts={"tickets": 40}, complete=True)
    inventory.write(path, whole, {}, zero_unseen=("whirligig",))
    wrote = json.loads(path.read_text(encoding="utf-8"))
    assert wrote["items"]["whirligig"]["count"] == 0 and "paper_planter" not in wrote["items"]
    assert inventory.held_or_unknown(path, "paper_planter") == (0, "")


# ---- BF: brain/buyer ------------------------------------------------------------

def held(items, **kw):
    out = buyer.Held(items)
    out.body = body(items, **kw)
    return out


def test_known_tells_zero_from_not_counted():
    assert buyer.known(None, "diamond_egg") is None
    assert buyer.known({"royal_jelly": 4}, "diamond_egg") == 0          # a caller's own dict
    assert buyer.known(held({"royal_jelly": 4}), "diamond_egg") == 0    # read to the end
    assert buyer.known(held({"royal_jelly": 4}, complete=False), "diamond_egg") is None
    assert buyer.known(held({"diamond_egg": 2}, complete=False), "diamond_egg") == 2


def test_no_diamond_egg_is_bought_on_a_count_nobody_read():
    on = Spend(**{"economy.tickets.diamond_eggs": True})
    goals = plan([diamond_mask()], 0)
    (was,) = buyer.ticket_purchases(goals, 9_000, {}, on)        # before: 0 held, buys 5
    assert was.can_buy and was.count == 5
    (egg,) = buyer.ticket_purchases(goals, 9_000, held({}, complete=False), on)
    assert not egg.can_buy and not egg.ready and "did not count the Diamond Eggs" in egg.blocked
    (egg,) = buyer.ticket_purchases(goals, 9_000, held({}), on)  # read to the end: 0 is 0
    assert egg.can_buy and egg.count == 5


def test_from_files_carries_what_the_read_did_not_settle(tmp_path):
    (tmp_path / "inventory.json").write_text(
        json.dumps(body({"tickets": 9_000}, complete=False)), encoding="utf-8")
    on = Spend(**{"economy.tickets.diamond_eggs": True})
    got = buyer.from_files(plan([diamond_mask()], 0), tmp_path, honey=0, settings=on)
    eggs = [p for p in got.purchases if p.key == "diamond_egg"]
    assert eggs and not any(p.can_buy for p in eggs)
    assert "did not count" in eggs[0].blocked


def test_the_buyer_and_the_run_no_longer_write_or_zero_on_a_spend():
    src = (REPO / "src/hivemind/brain/buyer.py").read_text(encoding="utf-8")
    assert "held.get(DIAMOND_EGG_KEY) or 0" not in src
    assert 'held.get("royal_jelly") or 0' not in src and 'held.get("magic_bean") or 0' not in src
    farm = (REPO / "scripts/run_farm.py").read_text(encoding="utf-8")
    for key in ("paper_planter", "sunflower_seed", "tickets"):
        assert f'held_or_unknown("{key}")' in farm, key
    assert 'held_count("tickets")' not in farm and 'held_count("paper_planter")' not in farm
    assert "so the Sunflower Seeds held are not known" in farm


# ---- BG: brain/farm -------------------------------------------------------------

def legible(value, capacity=1_000_000):
    return Reading(Read.OK, value=value, capacity=capacity, bar_fill=value / capacity)


def bar(fill):
    return Reading(Read.UNREADABLE, bar_fill=fill)


def never():
    raise AssertionError("a legible counter needs no second look")


def test_a_legible_full_bag_ends_the_pass_on_one_look_as_before():
    full = legible(960_000)
    assert full_mid_pass(full, 0.95, never) is full
    assert full_mid_pass(legible(500_000), 0.95, never) is None


def test_a_bar_at_100_under_illegible_digits_ends_the_pass_on_two_looks():
    second = bar(1.0)
    assert full_mid_pass(bar(1.0), 0.95, lambda: second) is second
    assert full_mid_pass(bar(1.0), 0.95, lambda: bar(0.4)) is None      # one frame is not enough
    assert full_mid_pass(bar(1.0), 0.95, lambda: Reading(Read.NO_HUD)) is None
    assert full_mid_pass(bar(0.6), 0.95, never) is None
    assert full_mid_pass(Reading(Read.NO_HUD), 0.95, never) is None     # nothing read: gathers on
    now_legible = legible(990_000)
    assert full_mid_pass(bar(1.0), 0.95, lambda: now_legible) is now_legible


def test_the_gather_loop_uses_it_and_the_convert_baseline_says_why_it_is_zero():
    src = (REPO / "src/hivemind/brain/farm.py").read_text(encoding="utf-8")
    assert "full_mid_pass(bag, self.full_at," in src
    assert 'FULL_MID_PASS == "on" and bag.ok and bag.fill' not in src
    assert "0 FOR AN UNREAD COUNTER IS MEANT HERE" in src
