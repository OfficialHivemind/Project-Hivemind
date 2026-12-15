"""Label the unsure reads the bot kept (ROADMAP T1, telemetry/unsure).

While the setting learn.keep_unsure is on, a reader that is unsure keeps the
small crop it looked at under var/unsure/<reader>/ (<id>.png + queue.jsonl).
This lists that queue and moves a crop, with the right answer typed by a
person, into a fixtures folder laid out like tests/fixtures/inventory/*:
the pictures and a labels.json beside them.

    python tools/label_unsure.py --list [--reader inventory_count]
    python tools/label_unsure.py --label <id> "x83"
    python tools/label_unsure.py --skip <id>

    --queue DIR   the queue (default var/unsure)
    --out DIR     where labelled crops go (default tests/fixtures/unsure);
                  <out>/<reader>/<id>.png and <out>/<reader>/labels.json:
                  {"_note": ..., "items": {"<id>.png": {"truth", "guess",
                  "why", "box", "kept_at"}}}

An <id> may be given as "<reader>/<id>" when two readers kept the same one.
Labelling or skipping takes the crop out of the queue. Nothing is sent
anywhere; look at a crop before committing it to the repo.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import time
from pathlib import Path

import hivemind
from hivemind.telemetry import unsure

REPO = Path(hivemind.__file__).resolve().parents[2]
OUT = REPO / "tests" / "fixtures" / "unsure"
NOTE = ("Crops a reader was unsure of (telemetry/unsure, ROADMAP T1), each "
        "labelled by a person with tools/label_unsure.py: `truth` is what the "
        "picture really says, `guess` what the reader read.")


def find(queue: Path, ref: str) -> list[dict]:
    reader, _, cid = ref.rpartition("/")
    return [r for r in unsure.entries(queue, reader or None) if r.get("id") == cid]


def one(queue: Path, ref: str) -> dict | None:
    got = find(queue, ref)
    if not got:
        print(f"no kept crop {ref!r} in {queue}", file=sys.stderr)
        return None
    if len(got) > 1:
        print(f"{ref!r} is in {len(got)} readers' queues: give it as <reader>/<id> "
              f"({', '.join(r['reader'] for r in got)})", file=sys.stderr)
        return None
    return got[0]


def list_queue(queue: Path, reader: str | None, out=sys.stdout) -> int:
    rows = unsure.entries(queue, reader)
    for r in rows:
        when = time.strftime("%Y-%m-%d %H:%M", time.localtime(float(r.get("time") or 0)))
        print(f"{r['reader']}/{r['id']}  {when}  guess {r.get('guess')!r}  — {r.get('why')}",
              file=out)
    print(f"{len(rows)} crop{'' if len(rows) == 1 else 's'} to label", file=out)
    return 0


def label(queue: Path, out_root: Path, ref: str, truth: str) -> int:
    r = one(queue, ref)
    if r is None:
        return 1
    folder = out_root / r["reader"]
    folder.mkdir(parents=True, exist_ok=True)
    name = f"{r['id']}.png"
    shutil.copyfile(r["path"], folder / name)
    path = folder / "labels.json"
    try:
        body = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        body = {}
    body.setdefault("_note", NOTE)
    body.setdefault("items", {})[name] = {
        "truth": truth, "guess": r.get("guess", ""), "why": r.get("why", ""),
        "box": r.get("box"), "kept_at": r.get("time")}
    path.write_text(json.dumps(body, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    unsure.remove(queue, r["reader"], r["id"])
    print(f"labelled {r['reader']}/{r['id']} as {truth!r} -> {folder / name}")
    return 0


def skip(queue: Path, ref: str) -> int:
    r = one(queue, ref)
    if r is None:
        return 1
    unsure.remove(queue, r["reader"], r["id"])
    print(f"skipped {r['reader']}/{r['id']} (taken out of the queue)")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--queue", type=Path, default=None)
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--reader", default=None)
    act = ap.add_mutually_exclusive_group(required=True)
    act.add_argument("--list", action="store_true")
    act.add_argument("--label", nargs=2, metavar=("ID", "TRUTH"))
    act.add_argument("--skip", metavar="ID")
    args = ap.parse_args(argv)
    queue = args.queue if args.queue is not None else unsure.root()
    if args.list:
        return list_queue(queue, args.reader)
    if args.label:
        return label(queue, args.out, args.label[0], args.label[1])
    return skip(queue, args.skip)


if __name__ == "__main__":
    sys.exit(main())
