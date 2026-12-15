"""Two walks out in a row that miss with a trusted slot drop the trust (alt,
public server, 15 Dec: three empty trips after 'trusting slot 2')."""
from types import SimpleNamespace

from hivemind.nav import journey as jmod


def _journey():
    j = jmod.Journey.__new__(jmod.Journey)
    j.slot_trusted, j.hive_slot, j._slot_reads = True, 2, [1.8, 2.1]
    j.runner = SimpleNamespace(hive_slot=2)
    return j


def test_two_misses_drop_it():
    j = _journey()
    assert j.walk_out_result(False) == ""
    said = j.walk_out_result(False)
    assert "no longer trusted" in said
    assert not j.slot_trusted and j._slot_reads == [] and j.runner.hive_slot is None


def test_a_landing_between_resets_the_count():
    j = _journey()
    j.walk_out_result(False)
    j.walk_out_result(True)
    assert j.walk_out_result(False) == "" and j.slot_trusted


def test_an_untrusted_slot_is_left_alone():
    j = _journey()
    j.slot_trusted = False
    assert j.walk_out_result(False) == "" and j.walk_out_result(False) == ""


def test_a_dropped_slot_is_remembered():
    j = _journey()
    j.walk_out_result(False)
    j.walk_out_result(False)
    assert 2 in j._bad_slots

