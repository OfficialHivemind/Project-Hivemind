"""ROADMAP A17: the minute of the hour (world/clock), on the UTC hour."""
import datetime as dt
import pathlib
import time

import pytest

import hivemind
from hivemind.brain import calendar
from hivemind.world import clock
from hivemind.world.timers import FieldGuard, load_guards

ROOT = pathlib.Path(hivemind.__file__).resolve().parents[2]
UTC = dt.timezone.utc
HOUR = 1_760_000_400.0            # a whole UTC hour, epoch
assert HOUR % 3600 == 0


def at(h, m, s, tz=UTC):
    return dt.datetime(2026, 12, 16, h, m, s, tzinfo=tz)


@pytest.mark.parametrize("when, minute, to_next", [
    (at(10, 0, 0), 0, 3600.0),
    (at(10, 0, 1), 0, 3599.0),
    (at(10, 14, 30), 14, 2730.0),
    (at(10, 59, 59), 59, 1.0),
    (at(23, 59, 59), 59, 1.0),
])
def test_minute_and_seconds_to_next_hour(when, minute, to_next):
    assert clock.minute_of_hour(when) == minute
    assert clock.seconds_to_next_hour(when) == pytest.approx(to_next)
    assert clock.minute_of_hour(when.timestamp()) == minute     # epoch too


def test_half_hour_zone_gives_the_utc_minute():
    adelaide = dt.timezone(dt.timedelta(hours=9, minutes=30))
    when = at(19, 40, 0, adelaide)            # 10:10 UTC
    assert when.minute == 40
    assert clock.minute_of_hour(when) == 10
    assert clock.seconds_to_next_hour(when) == pytest.approx(50 * 60)
    india = dt.timezone(dt.timedelta(hours=5, minutes=30))
    assert clock.minute_of_hour(at(15, 45, 0, india)) == 15


def test_default_is_the_pc_clock():
    before = time.gmtime().tm_min
    got = clock.minute_of_hour()
    assert got in (before, (before + 1) % 60)


def test_matches_gmtime_over_a_day():
    for t in range(int(HOUR), int(HOUR) + 86400, 37):
        assert clock.minute_of_hour(t) == time.gmtime(t).tm_min
        assert clock.minute_of_hour(t + 0.999) == time.gmtime(t).tm_min


def test_named_hourly_things_are_the_timers_rows_with_a_minute():
    assert clock.hourly_things() == ["coconut_crab", "mondo_chick"]


@pytest.mark.parametrize("past, wait", [
    (0, 0.0), (5 * 60, 0.0), (899, 0.0),        # under way
    (900, 2700.0), (30 * 60, 1800.0), (3599, 1.0),
])
def test_mondo_chick_countdown(past, wait):
    assert clock.seconds_until("mondo_chick", HOUR + past) == pytest.approx(wait)


def test_coconut_crab_is_always_there():
    # timers.yaml: it holds the field all the time (stays_s 3600).
    for past in (0, 1, 1800, 3599):
        assert clock.seconds_until("coconut_crab", HOUR + past) == 0.0


def test_unknown_name_is_refused():
    with pytest.raises(KeyError):
        clock.seconds_until("wealth_clock", HOUR)   # counted from the join


def _old_visit(guard, now):
    arrives = now - now % 3600.0 + guard.minute * 60.0
    if now < arrives - 3600.0 + guard.stays_s:
        arrives -= 3600.0
    elif now >= arrives + guard.stays_s:
        arrives += 3600.0
    return arrives, arrives + guard.stays_s


def test_field_guard_visit_unchanged():
    guards = list(load_guards().values()) + [FieldGuard("x", "X", "f", 20, 600.0)]
    for g in guards:
        for t in [HOUR + k * 61.3 for k in range(-70, 130)] + [HOUR, int(HOUR) + 7]:
            assert g.visit(t) == _old_visit(g, t)


def _old_mondo_window(now):
    hour_start = now - (now % 3600.0)
    minute = (now % 3600.0) / 60.0
    return None if minute > calendar.MONDO_WINDOW_END_MINUTE else hour_start


def test_calendar_mondo_unchanged():
    for k in range(-40, 200):
        t = HOUR + k * 29.7
        got = calendar._mondo(t, {})
        old = _old_mondo_window(t)
        assert (got is None) == (old is None), t
        if got is not None:
            assert got.starts_at == old


def test_run_farm_stickbug_uses_the_clock():
    src = (ROOT / "scripts" / "run_farm.py").read_text(encoding="utf-8")
    assert "stickbug_mod.would(settings, clock_mod.minute_of_hour())" in src
    assert "gmtime().tm_min" not in src
    # and the number is the one it replaced
    for t in (HOUR, HOUR + 59 * 60 + 59.5, HOUR + 15 * 60):
        assert clock.minute_of_hour(t) == time.gmtime(t).tm_min
