"""How well this PC's "Make Honey" prompt matches the bot's templates.
Reads pictures only; presses nothing, opens nothing.

    python tools/prompt_score.py var/respawn/*-pad.jpg  [more pictures]

The walk home stops its last strafe on this match (act/hiverow, with
vision/screenstate.make_honey_present at MAKE_HONEY_THRESHOLD). A client
whose prompt is drawn a little differently scores under it, and then the
strafe walks straight over our own pad. For each picture: the best score of
each template anywhere in the top band, where, and what the bot would say.
"""
import sys
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from hivemind.vision import screenstate as ss  # noqa: E402


def best(frame, name):
    template = ss._ui_template(name)
    if template is None:
        return None
    band = frame[:min(ss.MAKE_HONEY_BAND_ROWS, frame.shape[0]), :, :3]
    if band.shape[0] < template.shape[0] or band.shape[1] < template.shape[1]:
        return None
    score = cv2.matchTemplate(band, template[:, :, :3], cv2.TM_CCOEFF_NORMED)
    _lo, hi, _at, at = cv2.minMaxLoc(score)
    return float(hi), at


def main(paths) -> int:
    print(f"thresholds: full {ss.MAKE_HONEY_THRESHOLD}, empty {ss.MAKE_HONEY_EMPTY_THRESHOLD}")
    for path in paths:
        frame = cv2.imread(str(path))
        if frame is None:
            print(f"{path}: not a picture")
            continue
        full = best(frame, ss.MAKE_HONEY_TEMPLATE)
        empties = [e for e in (best(frame, n) for n in ss.MAKE_HONEY_EMPTY_TEMPLATES) if e]
        empty = max(empties) if empties else None
        said = ss.make_honey_present(frame)
        print(f"{Path(path).name}: {frame.shape[1]}x{frame.shape[0]}"
              f" | full {full and round(full[0], 3)} at {full and full[1]}"
              f" | empty {empty and round(empty[0], 3)} at {empty and empty[1]}"
              f" | the bot says {'AT THE HIVE' if said else 'not at the hive'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
