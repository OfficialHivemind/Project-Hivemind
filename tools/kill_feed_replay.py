"""WN15 replay, read-only: would "don't trust a field name the feed gives soon
after a kill of a mob from another field" have changed the leavings?

    python tools/kill_feed_replay.py --date 2026-12-15 farm19.log farm22.log ...

The feed names a field on a PICKUP and does not say whose: bees that chase a
Mushroom Ladybug over the border bring back loot "(from Mushroom Field)", and
the bot then believes the character is in Mushroom (the Windows Claude's 15 Dec
leavings, docs/team/windows-2026-12-15-leavings/). The rule replayed here: a
feed line naming a field other than --aim, within N s after a kill of a mob
that does not live in --aim (data/knowledge/mobs.yaml), is HELD (not trusted)
unless the field classifier agrees.

The classifier's per-look answers are not in the log, so this asks its own
copy: trained on the SEED gallery only (data/models/fieldsense.npz, nothing
from the runs being replayed), it scores the live shards' frames
(var/fieldsense/live-*.npz, saved with their times) from --window s before to
--window s after each held line. "agrees" = most of those frames' top class is
the field the feed named. Nothing is changed; the bot is not run. Lines with
"code=" are never read.
"""
from __future__ import annotations

import argparse
import collections
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import leaving  # noqa: E402  (tools/leaving.py: the trips and their feed lines)

KILL = re.compile(r"reward feed: an? ([A-Za-z][A-Za-z ]*?) was defeated")


def mob_homes(path: Path = ROOT / "data" / "knowledge" / "mobs.yaml") -> dict[str, set]:
    """{"ladybug": {"mushroom", "clover", "strawberry"}, ...}"""
    import yaml
    body = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    mobs = body.get("mobs", body)
    return {str(k): set((v or {}).get("fields") or {})
            for k, v in mobs.items() if isinstance(v, dict)}


def slug(name: str) -> str:
    return name.strip().lower().replace(" ", "_")


def kills(lines) -> list[tuple[int, str]]:
    """(seconds of the day, mob slug) for every kill line."""
    out = []
    for line in lines:
        clock = leaving.CLOCK.match(line)
        if not clock:
            continue
        hit = KILL.search(clock.group(4))
        if hit:
            out.append((leaving.seconds(clock), slug(hit.group(1))))
    return out


def held(at: int, named: str, kill_list, n: int, aim: str, homes: dict) -> tuple | None:
    """The latest kill of a mob that does not live in `aim`, 0..n s before a
    feed line at `at` naming `named` (a field other than `aim`); None if no
    such kill, so the line is trusted as before."""
    if named == aim:
        return None
    for t, mob in reversed(kill_list):
        if 0 <= at - t <= n and aim not in homes.get(mob, {aim}):
            return t, mob
    return None


def agrees(named: str, looks: list[str]) -> bool | None:
    """Does most of the classifier's looks say `named`? None with no looks."""
    if not looks:
        return None
    return collections.Counter(looks).most_common(1)[0][0] == named


def seed_classifier():
    """The field classifier trained on the seed gallery only."""
    from hivemind.vision import fieldsense as fs
    gallery = fs.Gallery()
    gallery.load(Path(fs.MODEL), "seed")
    idx = gallery.rows()
    model = fs.Classifier.train(fs.unquantise(gallery.codes[idx]),
                                [gallery.labels[i] for i in idx])
    return fs, model


def live_looks(fs, model, live_dir: Path):
    """[(epoch, top class, the feed's own label)] for every saved live frame."""
    import numpy as np
    out = []
    for shard in sorted(live_dir.glob("live-*.npz")):
        with np.load(shard, allow_pickle=False) as z:
            codes, times, labels = z["codes"], z["times"], z["labels"]
        if not len(codes):
            continue
        scores = model.scores(fs.unquantise(codes))
        for t, row, label in zip(times, scores, labels):
            out.append((float(t), model.classes[int(np.argmax(row))], str(label)))
    return sorted(out)


def epoch_of(day: str, seconds: int) -> float:
    base = time.mktime(time.strptime(day, "%Y-%m-%d"))
    return base + seconds


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("logs", nargs="+", type=Path)
    parser.add_argument("--date", required=True, help="the logs' day, YYYY-MM-DD (local)")
    parser.add_argument("--aim", default="sunflower")
    parser.add_argument("--n", default="10,20,30")
    parser.add_argument("--window", type=float, default=10.0)
    parser.add_argument("--live", type=Path, default=ROOT / "var" / "fieldsense")
    parser.add_argument("--no-classifier", action="store_true")
    args = parser.parse_args()
    ns = [int(x) for x in args.n.split(",")]
    homes = mob_homes()
    looks = []
    if not args.no_classifier:
        fs, model = seed_classifier()
        looks = live_looks(fs, model, args.live)
        print(f"classifier: seed only, {len(model.classes)} places; "
              f"{len(looks)} live frames in {args.live}")
    totals = {n: [0, 0] for n in ns}        # n -> [other-field lines, held]
    for log in args.logs:
        lines = [x for x in log.read_text(encoding="utf-8", errors="replace").splitlines()
                 if "code=" not in x]
        kill_list = kills(lines)
        for number, _press, start, _end, feed in leaving.trips(lines):
            first = True
            for offset, named, _i in feed:
                if named == args.aim:
                    continue
                at = start + offset
                e = epoch_of(args.date, at)
                near = [top for t, top, _l in looks if abs(t - e) <= args.window]
                said = agrees(named, near)
                cells = []
                for n in ns:
                    totals[n][0] += 1
                    why = held(at, named, kill_list, n, args.aim, homes)
                    if why and said is not True:
                        totals[n][1] += 1
                        cells.append(f"N={n}: HELD ({why[1]} {at - why[0]} s before)")
                    elif why:
                        cells.append(f"N={n}: kept, the classifier agrees")
                    else:
                        cells.append(f"N={n}: kept, no kill")
                if first:
                    seen = dict(collections.Counter(near).most_common(3)) if near else "no frames"
                    print(f"{log.name} trip {number}: leaves for {named} at {offset} s | "
                          + " | ".join(cells) + f" | classifier ±{args.window:.0f} s: {seen}")
                first = False
    for n in ns:
        lines_n, held_n = totals[n]
        print(f"N={n}: {held_n} of {lines_n} other-field feed line(s) held")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
