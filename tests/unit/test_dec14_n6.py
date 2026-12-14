"""N6 (STATUS 2026-12-14 22:15): a field the walk only passed over says so.

Run 5 on Windows was Sunflower only and its report led with "best dandelion:
6,958 pollen in 3s (2,245/s over 1 visit)" -- three seconds of the walk out.
"""
from hivemind.brain.fieldnotes import CROSSED_UNDER_SECONDS, FieldNotes, Note


def paid(field, pollen, seconds, visits=1, aimed=0):
    return Note(field=field, pollen=pollen, seconds=seconds, visits=visits,
                proven=True, aimed=aimed)


def test_a_field_walked_over_says_crossed_on_the_way():
    note = paid("dandelion", 6958, 3.0)
    assert note.crossed
    said = note.describe()
    assert said == ("dandelion: 6,958 pollen in 3s, crossed on the way "
                    "(no trip aimed here)")
    assert "/s" not in said            # three seconds is no rate


def test_a_field_a_trip_aimed_at_is_never_crossed_however_short():
    note = paid("sunflower", 500, 4.0, aimed=1)
    assert not note.crossed
    assert "over 1 visit" in note.describe()


def test_ten_seconds_there_is_a_stay_even_with_no_aim():
    # notes saved before `aimed` was kept load with 0: the seconds decide
    assert not paid("sunflower", 84544, 411.0).crossed
    assert not paid("clover", 900, CROSSED_UNDER_SECONDS).crossed
    assert paid("clover", 900, CROSSED_UNDER_SECONDS - 0.1).crossed


def test_the_head_line_does_not_call_a_crossed_field_the_best():
    notes = FieldNotes()
    notes.notes["dandelion"] = paid("dandelion", 6958, 3.0)
    notes.notes["sunflower"] = paid("sunflower", 84544, 411.0, visits=3)
    head = notes.describe()
    assert "2 fields seen, 2 of them paying" in head
    assert "best sunflower" in head and "best dandelion" not in head
    # the line itself stays in the list under it: it is true
    assert any(n.field == "dandelion" for n in notes.best())


def test_only_crossed_fields_gives_no_best():
    notes = FieldNotes()
    notes.notes["dandelion"] = paid("dandelion", 6958, 3.0)
    assert "best" not in notes.describe()


def test_arrived_and_travel_failed_both_count_an_aim_and_it_survives_a_save(tmp_path):
    notes = FieldNotes()
    notes.arrived("sunflower")
    notes.travel_failed("rose", at=1.0)
    notes.travel_failed("rose", at=2.0)
    assert notes.known("sunflower").aimed == 1
    assert notes.known("rose").aimed == 2
    path = notes.save(tmp_path / "field_notes.json")
    again = FieldNotes()
    again.load(path)
    assert again.known("sunflower").aimed == 1
    assert again.known("rose").aimed == 2


def test_a_file_from_before_aimed_was_kept_loads_as_zero(tmp_path):
    notes = FieldNotes()
    notes.notes["dandelion"] = paid("dandelion", 6958, 3.0)
    path = notes.save(tmp_path / "field_notes.json")
    path.write_text(path.read_text().replace('"aimed": 0,', ""))
    again = FieldNotes()
    again.load(path)
    assert again.known("dandelion").aimed == 0
    assert again.known("dandelion").crossed


def test_the_alias_fold_carries_the_aims(tmp_path):
    # rose's trips were once filed under the router node "rose_field"
    notes = FieldNotes()
    notes.arrived("rose_field")
    notes.arrived("rose_field")
    notes.arrived("rose")
    path = notes.save(tmp_path / "field_notes.json")
    again = FieldNotes()
    again.load(path)
    assert again.known("rose_field") is None
    assert again.known("rose").aimed == 3
