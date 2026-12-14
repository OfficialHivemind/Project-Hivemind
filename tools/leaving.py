"""When did each trip's gather first name another field? Reads farm logs only.

    python tools/leaving.py farm19.log farm22.log [--before 20]

One line a trip: the sprinkler's first press, the gather's length, the first
feed line, the first feed line naming a field other than --aim (or none), and
the whole trail of feed lines. A trip begins at its first "sprinkler:" line
and ends at "the trip aimed at", "cycle N:" or the HUD stop. With --before N
it also prints the N log lines before each leaving, whole. Lines carrying
"code=" (the share link) are never read.
"""
import argparse
import re
from pathlib import Path

CLOCK = re.compile(r"^\s*(\d\d):(\d\d):(\d\d)\s+(.*)$")
FEED = re.compile(r"I am in the (\w+) field \(feed\)$")
ENDS = re.compile(r"the trip aimed at|cycle \d+:|.*HUD did not appear")


def seconds(match) -> int:
    return int(match.group(1)) * 3600 + int(match.group(2)) * 60 + int(match.group(3))


def trips(lines):
    """Yield (number, first_press, start_s, end_s, [(s, field, line_index)])."""
    number, start, press, feed = 0, None, "", []
    for index, line in enumerate(lines):
        match = CLOCK.match(line)
        if not match:
            continue
        at, text = seconds(match), match.group(4)
        if start is None:
            if text.startswith("sprinkler: "):
                number, start, feed = number + 1, at, []
                press = "placed" if text.startswith("sprinkler: placed") else "refused" if "refused" in text else "other"
            continue
        named = FEED.match(text)
        if named:
            feed.append((at - start, named.group(1), index))
        if ENDS.match(text):
            yield number, press, start, at, feed
            start = None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("logs", nargs="+", type=Path)
    parser.add_argument("--aim", default="sunflower")
    parser.add_argument("--before", type=int, default=0)
    parser.add_argument("--width", type=int, default=300)
    args = parser.parse_args()
    for log in args.logs:
        lines = [line for line in log.read_text(encoding="utf-8", errors="replace").splitlines() if "code=" not in line]
        for number, press, start, end, feed in trips(lines):
            left = next(((s, name, i) for s, name, i in feed if name != args.aim), None)
            trail = " ".join(f"{name[:4]}@{s}" for s, name, _ in feed) or "no feed line"
            where = f"{left[0]} {left[1]}" if left else "none"
            print(f"{log.name} trip {number} | {press} | {end - start} s | left: {where} | {trail}")
            if left and args.before:
                for line in lines[max(0, left[2] - args.before):left[2] + 1]:
                    print("    " + line.strip()[:args.width])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
