"""B10: the shortest order for a batch of errands, by MEASURED route times. LOOK-ONLY.

One question when two or more errands are due at once: in what order is the
whole trip shortest -- out from the hive, every stop, back to the hive -- and
how much would that save against the order the bot is about to walk? It
answers from what is measured, and says why. Nothing here walks, presses or
reorders anything; run_farm only prints the verdict while B10_LIVE is False.

A LEG is the time from one place to the next: the best MEASURED median among
the ways the caller knows between them (`leg_seconds(a, b)`). The caller may
return the seconds alone, or `(seconds, how)` to name which way was cheapest
(say "the red cannon" against "the walk"); `measured_leg` builds that from a
route graph and a skill book's medians.

UNKNOWN IS NOT 0. A leg with no measured time makes every order that uses it
UNKNOWN, and an unknown total is never compared: no saving is claimed against
an order that cannot be timed, and a "best" order is only ever one whose every
leg was measured.

THE SEARCH. Up to EXACT_MAX_STOPS stops it tries every order (7! = 5,040, a
few milliseconds); past that a nearest-next tour from the start, improved by
2-opt, and the planned order itself if that is better -- so the answer is
never worse than what was planned.

WHAT IS MODELLED, AND WHAT IS NOT. Only the ways act/routes.py can run and the
skill book times: the recorded walks (`natro_out_*`, `natro_home_*`,
`natro_back_*`), Natro's red cannon flights (`*_via_red_cannon`, whose glide is
part of the flight -- act/routes GLIDES), and the respawn back to the hive (the
caller's measured seconds). The Blue and Yellow cannons, the Parachute and the
Glider as ways of their own are NOT modelled: no route here uses them and no
time for them is measured, so none is invented.
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass, field

# Up to this many stops every order is tried; above it, nearest-next + 2-opt.
EXACT_MAX_STOPS = 7
# A saving under this many seconds is a tie: the planned order is kept. Route
# medians are whole-ish seconds, and a second's difference is noise.
MIN_SAVING_S = 1.0
# The place every batch starts from and ends at.
HUB = "hive"
# How a way is named on the line, by its route name.
RESPAWN = "a respawn"


@dataclass
class Leg:
    start: str
    end: str
    seconds: float | None
    how: str = ""


@dataclass
class Tour:
    """An order of stops from `start` back to `end`, with its legs timed."""
    start: str
    stops: list[str]
    end: str
    legs: list[Leg] = field(default_factory=list)

    @property
    def total(self) -> float | None:
        """None when any leg is unknown: an unknown total is never compared."""
        if any(leg.seconds is None for leg in self.legs):
            return None
        return float(sum(leg.seconds for leg in self.legs))

    @property
    def unknown(self) -> list[Leg]:
        return [leg for leg in self.legs if leg.seconds is None]

    @property
    def places(self) -> list[str]:
        return [self.start, *self.stops, self.end]


@dataclass
class Verdict:
    planned: Tour
    best: Tour | None          # None: no order could be timed whole
    saving: float | None       # None: unknown; 0.0: keep the planned order
    unknown: list[Leg] = field(default_factory=list)


def _read(value) -> tuple[float | None, str]:
    """A leg_seconds answer as (seconds, how); a bad or non-positive number is
    unknown."""
    how = ""
    if isinstance(value, tuple):
        how = value[1] if len(value) > 1 else ""
        value = value[0] if value else None
    try:
        seconds = float(value) if value is not None else None
    except (TypeError, ValueError):
        seconds = None
    if seconds is not None and not seconds >= 0:      # negative or NaN
        seconds = None
    return seconds, str(how or "")


def tour(start: str, stops, leg_seconds, end: str | None = None) -> Tour:
    """The tour start -> each stop in the order given -> end (default start)."""
    end = start if end is None else end
    stops = list(stops)
    places = [start, *stops, end]
    legs = []
    for a, b in zip(places, places[1:]):
        seconds, how = _read(leg_seconds(a, b))
        legs.append(Leg(a, b, seconds, how))
    return Tour(start, stops, end, legs)


def _cost_table(start, stops, end, leg_seconds) -> dict:
    """Every pair's (seconds, how), asked once each."""
    nodes = [start, *stops]
    table = {}
    for a in nodes:
        for b in [*stops, end]:
            if a != b and (a, b) not in table:
                table[(a, b)] = _read(leg_seconds(a, b))
    return table


def _total(order, start, end, table) -> float | None:
    places = [start, *order, end]
    total = 0.0
    for a, b in zip(places, places[1:]):
        seconds = table.get((a, b), (None, ""))[0] if a != b else 0.0
        if seconds is None:
            return None
        total += seconds
    return total


def _exact(stops, start, end, table) -> list | None:
    best, best_total = None, None
    for order in itertools.permutations(stops):
        total = _total(order, start, end, table)
        if total is not None and (best_total is None or total < best_total - 1e-9):
            best, best_total = list(order), total
    return best


def _greedy(stops, start, end, table) -> list | None:
    """Nearest-next by measured legs, then 2-opt; None when it gets stuck on
    unknown legs."""
    left, order, here = list(stops), [], start
    while left:
        known = [(table.get((here, s), (None, ""))[0], i) for i, s in enumerate(left)]
        known = [(sec, i) for sec, i in known if sec is not None]
        if not known:
            return None
        _sec, i = min(known)
        here = left.pop(i)
        order.append(here)
    total = _total(order, start, end, table)
    if total is None:
        return None
    improved = True
    while improved:
        improved = False
        for i in range(len(order) - 1):
            for j in range(i + 1, len(order)):
                cand = order[:i] + order[i:j + 1][::-1] + order[j + 1:]
                t = _total(cand, start, end, table)
                if t is not None and t < total - 1e-9:
                    order, total, improved = cand, t, True
    return order


def best_order(start: str, stops, leg_seconds, end: str | None = None,
               planned=None) -> Tour | None:
    """The shortest fully measured order of `stops`, or None when no order
    could be timed whole. Exact for EXACT_MAX_STOPS stops or fewer, else
    nearest-next + 2-opt, never worse than `planned` (default: `stops` as
    given) when that one is measured."""
    end = start if end is None else end
    stops = list(stops)
    planned = list(planned) if planned is not None else stops
    table = _cost_table(start, stops, end, leg_seconds)
    if len(stops) <= EXACT_MAX_STOPS:
        order = _exact(stops, start, end, table)
    else:
        order = _greedy(stops, start, end, table)
        given = _total(planned, start, end, table)
        mine = _total(order, start, end, table) if order is not None else None
        if given is not None and (mine is None or given <= mine):
            order = planned
    if order is None:
        return None
    return tour(start, order, lambda a, b: table.get((a, b), (None, "")), end)


def judge(start: str, planned, leg_seconds, end: str | None = None) -> Verdict:
    """The planned order against the best measured one. The saving is None
    when the planned order cannot be timed (never claimed against an unknown),
    0.0 when the planned order is already best (or within MIN_SAVING_S)."""
    planned = list(planned)
    now = tour(start, planned, leg_seconds, end)
    best = best_order(start, planned, leg_seconds, end, planned=planned)
    if now.total is None:
        return Verdict(now, best, None, now.unknown)
    if best is None or best.total is None or now.total - best.total < MIN_SAVING_S:
        return Verdict(now, now, 0.0, [])
    return Verdict(now, best, now.total - best.total, [])


def _pretty(place: str) -> str:
    return place.replace("_", " ")


def _arrow(places) -> str:
    return " → ".join(_pretty(p) for p in places)


def _hows(t: Tour) -> str:
    """'; hive → clover by the red cannon 18 s, ...' for the legs that name
    their way."""
    named = [f"{_pretty(leg.start)} → {_pretty(leg.end)} by {leg.how} {leg.seconds:.0f} s"
             for leg in t.legs if leg.how and leg.seconds is not None]
    return ("; cheapest measured: " + ", ".join(named)) if named else ""


def line(verdict: Verdict) -> str | None:
    """The look-only line, or None for a batch of fewer than two stops."""
    if len(verdict.planned.stops) < 2:
        return None
    if verdict.saving is None:
        legs = ", ".join(f"{_pretty(leg.start)} → {_pretty(leg.end)}"
                         for leg in verdict.unknown)
        return f"route would: can't judge — not measured: {legs}"
    if verdict.saving <= 0 or verdict.best is None:
        return (f"route would: keep the planned order (best measured): "
                f"{_arrow(verdict.planned.places)}, {verdict.planned.total:.0f} s"
                f"{_hows(verdict.planned)}")
    return (f"route would: {_arrow(verdict.best.places)}, {verdict.best.total:.0f} s, "
            f"saves ~{verdict.saving:.0f} s against the planned order "
            f"({verdict.planned.total:.0f} s){_hows(verdict.best)}")


def route_how(name: str, via: str = "") -> str:
    """How a route travels, in words, by its name and `via` only."""
    name = str(name or "")
    if via == "red_cannon" or "red_cannon" in name:
        return "the red cannon"
    return "the walk"


def measured_leg(a: str, b: str, edges, median, *, respawn_s: float | None = None,
                 hub: str = HUB, _depth: int = 0):
    """(seconds, how) for the cheapest MEASURED way from `a` to `b`, or
    (None, "") when none is measured.

    `edges` are route edges (`.name`, `.start`, `.end`, optional `.via`);
    `median(name)` is a route's measured median seconds or None. A leg to the
    hub may also be `respawn_s` (the caller's measured respawn). Two places
    with no direct route between them go through the hub, as the errand chain
    does today (a respawn home, then the next route out)."""
    options = []
    for e in edges:
        if getattr(e, "start", None) == a and getattr(e, "end", None) == b:
            try:
                took = median(e.name)
            except Exception:
                took = None
            if took:
                options.append((float(took), route_how(e.name, getattr(e, "via", ""))))
    if b == hub and a != hub and respawn_s:
        options.append((float(respawn_s), RESPAWN))
    if options:
        return min(options)
    direct = any(getattr(e, "start", None) == a and getattr(e, "end", None) == b
                 for e in edges)
    if not direct and _depth == 0 and hub not in (a, b):
        home, how_home = measured_leg(a, hub, edges, median, respawn_s=respawn_s,
                                      hub=hub, _depth=1)
        out, how_out = measured_leg(hub, b, edges, median, respawn_s=respawn_s,
                                    hub=hub, _depth=1)
        if home is not None and out is not None:
            return home + out, f"{how_home} home and {how_out} out"
    return None, ""
