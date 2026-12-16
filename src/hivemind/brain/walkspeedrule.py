"""CP4 (ROADMAP): WHEN THE WALKING SPEED IS MEASURED AGAIN ON THE HIVE ROW.

run_farm measured it at most once every WALKSPEED_AGAIN_S (7 days), on the
first free pad before a claim (act/hive.measure_walkspeed). A new server's
claim can stand the character on a different pad, and a fresh account's speed
changes as it buys gear, so this rule also asks for a measure at each new hive
claim and after a speed item was bought since the last one.

SPEED ITEMS are only what the shipped data says moves the character faster:
the gear in data/knowledge/gear_prices.yaml whose `what` names "movespeed"
(Hiking Boots, Beekeeper's Boots on 16 Dec). No stats are guessed here. What
was bought is var/purchases.json's ok rows (run_farm keep_purchase: "at",
"item" the label, "ok"). Equipping leaves no record, so it is not seen.

Pure: no files, no clock, no game. run_farm reads the files and asks.
"""
from __future__ import annotations

AGAIN_S = 7 * 86400.0          # run_farm WALKSPEED_AGAIN_S, the old rule

NEVER = "never measured"
CLAIM = "a new hive claim since the last measure"
SPEED_ITEM = "a speed item bought since the last measure"
WEEK = "7 days since the last measure"

SPEED_WORD = "movespeed"       # how gear_prices.yaml names the stat


def _at(last_measure) -> float | None:
    """The time of the last good measure, or None when there is none."""
    if not isinstance(last_measure, dict):
        return None
    try:
        at = float(last_measure.get("at") or 0)
    except (TypeError, ValueError):
        return None
    return at if at > 0 else None


def walkspeed_due(last_measure: dict | None, now: float, *, claimed_since: bool,
                  speed_item_since: bool = False,
                  again_s: float = AGAIN_S) -> tuple[bool, str]:
    """(due, the reason in plain words) for measuring the walking speed again.

    `last_measure` is var/walkspeed.json's body ({"at": ..., "studs_per_s":
    ...}), None or one without an "at" for never. `claimed_since`: a new hive
    claim since that measure. `speed_item_since`: a speed item bought since it
    (speed_item_bought_since). A bought item is named before the claim: it is
    the reason the speed itself changed."""
    at = _at(last_measure)
    if at is None:
        return True, NEVER
    if speed_item_since:
        return True, SPEED_ITEM
    if claimed_since:
        return True, CLAIM
    if now - at >= again_s:
        return True, WEEK
    return False, ""


def speed_item_labels(gear: dict | None) -> set:
    """The lower-case labels of the gear whose `what` names movespeed
    (gear_prices.yaml's `gear:` map); an empty set for anything unreadable."""
    out = set()
    for key, row in ((gear or {}).items() if isinstance(gear, dict) else ()):
        if not isinstance(row, dict):
            continue
        if SPEED_WORD in str(row.get("what") or "").lower():
            out.add(str(row.get("label") or key).strip().lower())
    return out


def speed_item_bought_since(rows, since: float | None, labels) -> bool:
    """True when var/purchases.json's `rows` hold an ok purchase of one of
    `labels` after `since` (None: any time)."""
    names = {str(x).strip().lower() for x in (labels or ())}
    if not names or not isinstance(rows, list):
        return False
    for row in rows:
        if not isinstance(row, dict) or not row.get("ok"):
            continue
        if str(row.get("item") or "").strip().lower() not in names:
            continue
        try:
            at = float(row.get("at") or 0)
        except (TypeError, ValueError):
            continue
        if since is None or at > since:
            return True
    return False


def cp4_look(last_measure: dict | None, now: float, *, claimed_since: bool,
             speed_item_since: bool = False, live: bool = False,
             again_s: float = AGAIN_S) -> tuple[bool, str]:
    """(measure now, the line to say) where the old 7-day rule said no.

    Only asked when the old rule would not measure. Not due: (False, "").
    Due and not live: (False, the "would" line) -- nothing changes. Due and
    live: (True, the line saying why it measures)."""
    due, why = walkspeed_due(last_measure, now, claimed_since=claimed_since,
                             speed_item_since=speed_item_since, again_s=again_s)
    if not due:
        return False, ""
    if not live:
        return False, f"walkspeed: would re-measure: {why} (CP4 look-only)"
    return True, f"walkspeed: re-measuring: {why} (CP4)"
