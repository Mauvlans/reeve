from reeve.matches import MatchClock, split_matches


def test_fractional_wall_intervals_do_not_accumulate_rounding_error():
    c = MatchClock()
    value = None
    for n in range(601):
        value = c.update({"pop": [9, 20], "clock": None}, n * 2.13)
    assert value == 1278
    assert c.estimated


def test_midgame_without_clock_does_not_invent_a_start():
    c = MatchClock()
    assert c.update({"pop": [50, 100]}, 0) is None
    assert c.update({"pop": [51, 100]}, 20) is None
    assert not c.estimated


def test_one_bad_clock_does_not_replace_elapsed_time():
    c = MatchClock()
    assert c.update({"pop": [9, 20]}, 0) == 0
    assert c.update({"clock": 1342}, 2) == 2
    assert c.update({}, 4) == 4


def test_observed_clock_and_missing_reads_share_a_timeline():
    c = MatchClock()
    assert c.update({"clock": 300}, 100) == 300
    assert c.update({}, 102.5) == 302
    assert c.update({"clock": 305}, 105) == 305
    assert c.estimated


def test_starting_population_resets_but_zero_end_screen_does_not():
    rows = [{"t": 0, "values": {"pop": [9, 20]}},
            {"t": 2, "values": {"pop": [40, 100]}},
            {"t": 4, "values": {"pop": [0, 0]}},
            {"t": 6, "values": {"pop": [7, 15]}}]
    assert [len(g) for g in split_matches(rows)] == [3, 1]


def test_short_pause_does_not_split_and_long_gap_with_starting_pop_does():
    c = MatchClock()
    c.update({"pop": [9, 20]}, 0)
    assert not c.boundary({"pop": [9, 20]}, 45)
    assert c.boundary({"pop": [7, 15]}, 180)
