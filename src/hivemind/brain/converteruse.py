"""B13: where a Micro-Converter saves the most time. LOOK-ONLY (run_farm B13_LIVE).

One question at a full bag: is a Micro-Converter worth spending HERE, on this
walk home, or is it better kept? It answers from what is measured, and says
why. Nothing here presses a key or uses an item; run_farm only prints the
verdict while B13_LIVE is False.

  saved = the walk home + the convert at the hive + the walk back out
          - what standing still for a Micro-Converter takes
  worth = saved seconds x this field's measured honey a second

UNKNOWN IS NOT 0. A walk with no measured time, a converter whose own time was
never measured, a field with no measured rate or a count the inventory did not
read each give "do not use", with the unknown named.

INSTANT CONVERTERS ARE LEFT OUT: data/knowledge has no fact about them beyond
where two of them stand (errands.yaml, quests.yaml: landmarks on a route) --
no cooldown, no reach, no pay -- and game facts are not invented here.
"""
from __future__ import annotations

import statistics
from dataclasses import dataclass

# KEPT FOR RESCUES, never spent on a routine walk home. MEASURED 17-19 Oct
# (run-1045..1067, brain/decide HOME_BAR_COUNTS_MICRO): of 21 stranded walks
# home, 10 were rescued by a Micro-Converter (9 by a Whirligig, 2 rejoined,
# both with the Micro-Converter greyed or slow). A rescue saves a rejoin and the
# Wealth Clock's streak, far more than a routine walk's minute, and strandings
# came several an evening (six rescues in under two hours on 2026-10-07,
# run_farm MICRO_RESCUE_MIN_SHARE), so three stay back for them.
RESCUE_RESERVE = 3
# NOT FOR CRUMBS: a saving under this is within the spread of one walk's own
# timing (a walk's median moves by more than this between sessions), so it is
# not worth a converter that could rescue a stranded bag instead.
MIN_SAVING_S = 20.0
# A converter's own time is the median of at least this many measured uses.
MICRO_SECONDS_MIN_USES = 1


@dataclass
class ConverterVerdict:
    use: bool
    saved_s: float | None
    honey: float | None
    why: str


def micro_seconds(uses) -> float | None:
    """The median measured seconds one Micro-Converter use stood the character
    still (var/micro_converter.json's `took_s`), or None while none is."""
    took = []
    for use in uses or []:
        try:
            secs = float(use.get("took_s") or 0)
        except (AttributeError, TypeError, ValueError):
            continue
        if secs > 0:
            took.append(secs)
    return statistics.median(took) if len(took) >= MICRO_SECONDS_MIN_USES else None


def _honey(x: float) -> str:
    return f"{x / 1e6:.1f}M" if x >= 1e6 else f"{x:,.0f}"


def judge(round_trip_s: float | None, micro_s: float | None,
          honey_per_s: float | None, held: int | None,
          reserve: int = RESCUE_RESERVE, min_saving_s: float = MIN_SAVING_S
          ) -> ConverterVerdict:
    """Use a Micro-Converter at this full bag, or not, and why.

    round_trip_s: walk home + convert at the hive + walk back out (None: unknown).
    micro_s: what one Micro-Converter use takes (None: never measured).
    honey_per_s: this field's measured honey a second (None: unknown).
    held: Micro-Converters held (None: the inventory did not count them)."""
    unknown = [what for what, v in (("the walk home and back", round_trip_s),
                                    ("a Micro-Converter's own time", micro_s),
                                    ("this field's honey rate", honey_per_s),
                                    ("how many Micro-Converters are held", held))
               if v is None]
    if unknown:
        return ConverterVerdict(False, None, None,
                                "not measured: " + ", ".join(unknown))
    saved = float(round_trip_s) - float(micro_s)
    honey = max(0.0, saved) * float(honey_per_s)
    if held <= reserve:
        return ConverterVerdict(False, saved, honey,
                                f"{held} held, {reserve} kept for rescues")
    if saved < min_saving_s:
        return ConverterVerdict(False, saved, honey,
                                f"saves ~{saved:.0f} s, under the {min_saving_s:.0f} s "
                                f"worth a converter")
    if honey <= 0:
        return ConverterVerdict(False, saved, honey, "this field earns no honey now")
    return ConverterVerdict(True, saved, honey,
                            f"saves ~{saved:.0f} s (~{_honey(honey)} honey); "
                            f"{held} held, {reserve} kept for rescues")


def line(verdict: ConverterVerdict) -> str:
    """The one look-only line run_farm prints."""
    if verdict.use:
        return f"converter would: use a Micro-Converter here, {verdict.why}"
    return f"converter would: not — {verdict.why}"
