"""A slow PC reads the hive row one way only (Windows, 14-15 Dec): three runs
alike are the speed."""
from hivemind.act import hive

WINDOWS_LEFT = [30.4, 31.3, 30.3, 31.1, 31.3, 31.5, 31.3]


def test_every_three_windows_runs_in_a_row_give_a_speed():
    for k in range(3, len(WINDOWS_LEFT) + 1):
        got = hive.over_runs(WINDOWS_LEFT[:k])
        assert got is not None and 30.5 < got < 31.5


def test_two_runs_are_not_enough():
    assert hive.over_runs([31.3, 31.5]) is None


def test_a_run_under_a_speed_buff_spoils_it():
    assert hive.over_runs([31.3, 31.5, 38.0]) is None


def test_the_measure_hands_back_both_ways():
    ways: dict = {}
    t = [0.0]

    class Keys:
        def held(self, key):
            import contextlib
            return contextlib.nullcontext()

    def clock():
        t[0] += 0.5
        return t[0]
    got, why = hive.measure_walkspeed(Keys(), lambda: None, lambda f: False,
                                      clock=clock, sleep=lambda s: None, ways=ways)
    assert got is None and ways == {"left": None, "right": None}
    assert "looks a second" in why


# the Windows run logs' own prompt times (left, right), 14-15 Dec
RUN7 = ([1.25, 2.29, 3.61], [1.02, 2.06, 3.47, 3.84, 4.5, 5.6])
RUN8 = ([1.18, 2.51, 3.53], [1.04, 2.07, 3.43, 4.44, 5.49, 7.12])
RUN9 = ([1.16, 2.48, 3.49], [1.26, 2.28, 3.35, 4.61, 5.73, 7.55])
RUN20 = ([1.25, 2.33, 3.43], [1.11, 2.23, 3.3, 4.6, 5.63, 7.37])
RUN11 = ([1.28, 2.34, 3.63], [1.12, 2.11, 3.2, 4.54, 5.63, 7.03])


def test_most_of_the_pairs_give_the_windows_pc_a_speed():
    for run in (RUN8, RUN9, RUN11, RUN20):
        got = hive.pooled_walkspeed(run)
        assert got is not None and 30.0 < got < 33.0, (run, got)


def test_a_garbled_run_is_still_refused():
    assert hive.pooled_walkspeed(RUN7) is None


def test_one_pass_alone_is_not_a_pool():
    assert hive.pooled_walkspeed([RUN8[0]]) is None
