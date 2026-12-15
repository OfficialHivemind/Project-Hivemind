"""The minute of the hour, for the things that come on the real-world hour
(ROADMAP A17). Day or night is vision/night.is_night; this is the other half.

WHICH CLOCK. The repo already works in UTC for these: data/world/timers.yaml
says "ALL TIMES ARE UTC", world/timers.FieldGuard takes `now % 3600` of the
epoch, brain/calendar does the same for the Mondo window, and run_farm hands
act/stickbug `time.gmtime().tm_min`. This module keeps that. In a whole-hour
time zone the local minute and the UTC minute are the same number; in a
half-hour or 45-minute zone (UTC+9:30 Adelaide, UTC+5:30 India, UTC+5:45
Nepal) they are NOT, and the game keeps the full hour "not in time zones that
are a fractional number of hours away from UTC" (the wiki on the Mondo Chick,
quoted in world/timers.FieldGuard). So everything here is the UTC minute.

`now` may be an epoch (seconds, already UTC), an aware datetime, or a naive
datetime (read as the PC's local time, Python's own rule for .timestamp()).
Left out it is the PC clock, `time.time()`.

WHAT IT KNOWS ABOUT THE GAME: only the rows of data/world/timers.yaml that
carry `arrives_at_minute` and `stays_s` (`seconds_until`, `hourly_things`).
Nothing else is assumed here. The Wealth Clock is NOT one of them: its hour is
counted from the join (data/knowledge/errands.yaml wealth_clock, MEASURED),
not from the real hour.

IS THE PC CLOCK RIGHT? Nothing in the repo reads a trustworthy time today (no
NTP, no HTTP Date header, no time from Roblox), and this module adds no network
call. A skew check belongs here once such a time exists.
"""
from __future__ import annotations

import datetime as _dt
import time

HOUR_S = 3600.0


def epoch(now=None) -> float:
    """`now` as epoch seconds (UTC). None is the PC clock."""
    if now is None:
        return time.time()
    if isinstance(now, _dt.datetime):
        return now.timestamp()      # naive: the PC's local time
    return float(now)


def seconds_past_hour(now=None) -> float:
    """Seconds since the last full UTC hour, in [0, 3600)."""
    return epoch(now) % HOUR_S


def minute_of_hour(now=None) -> int:
    """The UTC minute of the hour, 0-59 (time.gmtime(now).tm_min)."""
    return int(seconds_past_hour(now) // 60.0)


def seconds_to_next_hour(now=None) -> float:
    """Seconds until the next full UTC hour, in (0, 3600]: 1 at xx:59:59,
    3600 at exactly xx:00:00 (that hour has just begun; the next is an hour
    off)."""
    return HOUR_S - seconds_past_hour(now)


def _guards() -> dict:
    # Imported here, not at the top: world/timers imports this module.
    from .timers import load_guards
    return {g.id: g for g in load_guards().values()}


def hourly_things() -> list[str]:
    """The ids data/world/timers.yaml gives a minute of the hour to."""
    return sorted(_guards())


def seconds_until(name: str, now=None) -> float:
    """Seconds until `name` (a timers.yaml id with `arrives_at_minute`, e.g.
    "mondo_chick") is there: 0 while its visit is under way, else the wait for
    its next arrival. Uses world/timers.FieldGuard.visit, the same arithmetic
    the planner's field guard uses. KeyError for a name timers.yaml gives no
    minute to."""
    guards = _guards()
    if name not in guards:
        raise KeyError(f"{name!r} has no arrives_at_minute in data/world/timers.yaml "
                       f"(known: {', '.join(sorted(guards)) or 'none'})")
    t = epoch(now)
    arrives, _leaves = guards[name].visit(t)
    return max(0.0, arrives - t)

