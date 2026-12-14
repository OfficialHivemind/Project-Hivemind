"""A picture handed over twice is no flow reading (slow PC, 15 Dec)."""
import numpy as np

from hivemind.vision.flow import FlowTracker


def _scene(shift):
    rng = np.random.default_rng(3)
    base = (rng.random((240, 320)) * 255).astype(np.uint8)
    base = np.kron(base[::8, ::8], np.ones((8, 8), dtype=np.uint8))
    return np.roll(base, shift, axis=1)


def test_the_same_picture_twice_is_no_reading_and_the_next_one_measures_from_it():
    t = FlowTracker(scale=1.0)
    assert t.update(_scene(0)) is None            # the first frame
    assert t.update(_scene(0)) is None            # the same picture again
    got = t.update(_scene(6))
    assert got is not None and abs(abs(got.dx) - 6) < 1.5
