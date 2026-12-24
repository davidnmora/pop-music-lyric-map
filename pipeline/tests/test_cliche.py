import numpy as np
import pandas as pd

from pipeline import cliche


def pairs(*both_ways):
    rows = [p for a, b in both_ways for p in ((a, b), (b, a))]
    return pd.DataFrame(rows, columns=["line", "other"])


def test_count_is_distinct_other_works_not_lines():
    # Line 0 is similar to two lines of song 1, one of song 2 and one of song 3; songs 2 and 3 are one work.
    song = np.array([0, 1, 1, 2, 3])
    counts = cliche.other_song_counts(pairs((0, 1), (0, 2), (0, 3), (0, 4)), song, np.array([0, 1, 2, 2]))
    assert counts[0] == 2


def test_near_identical_lines_of_a_song_count_once_and_the_most_shared_stays():
    keep = cliche.merge_near_identical(pairs((0, 1)), np.array([0, 0, 0]), np.array([3, 9, 1]))
    assert keep.tolist() == [False, True, True]


def test_a_dropped_line_does_not_drop_others():
    # 0-1-2 is a chain: 0 is the most shared and removes 1; 2 is not similar to 0 and stays.
    keep = cliche.merge_near_identical(pairs((0, 1), (1, 2)), np.array([0, 0, 0]), np.array([9, 5, 1]))
    assert keep.tolist() == [True, False, True]


def test_stock_phrase_beats_plain_speech_of_the_same_length():
    n = 400
    ordinariness = np.linspace(4, 7, n)
    log_count = ordinariness.copy()
    log_count[100] += 2
    above = log_count - cliche.expected_log_count(log_count, np.full(n, 5), ordinariness, np.ones(n, dtype=bool))
    assert above.argmax() == 100
    assert abs(above.mean()) < 1e-9


def test_ranks_and_resampling_agree_when_songs_are_far_apart():
    values, song = np.array([1.0, 1, 1, 5, 5, 5, 3, 3]), np.array([0, 0, 0, 1, 1, 1, 2, 2])
    assert cliche.ranks(cliche.song_means(values, song, 3)).tolist() == [3, 1, 2]
    assert (cliche.resampled_ranks(values, song, 3, np.random.default_rng(0)) == [3, 1, 2]).all()


def test_said_earlier_only_looks_back():
    debut = pd.to_datetime(["1965-01-01", "1980-01-01", "1980-01-01"]).to_numpy()
    assert cliche.said_earlier(pairs((0, 1), (1, 2)), np.array([0, 1, 2]), debut).tolist() == [False, True, False]


def test_families_take_the_most_shared_line_first_and_do_not_reuse_lines():
    # Line 0 is similar to 1, 2 and 3; line 3 also to 4 and 5. After family 0, line 3 is gone.
    song = np.arange(6)
    found = cliche.families(pairs((0, 1), (0, 2), (0, 3), (3, 4), (4, 5)), song, song, 5, np.ones(6, dtype=bool), np.ones(6))
    assert found[0][0] == 0 and set(found[0][1]) == {0, 1, 2, 3} and found[0][2] == 4
    assert set(found[1][1]) == {4, 5}


def test_dropped_g_counts_as_the_full_word():
    assert cliche.ordinariness_of_word("lovin'") >= cliche.ordinariness_of_word("loving")


def test_a_family_is_named_by_its_usual_wording_and_spelling():
    # Lines 0 and 1 are both similar to 2 and 3 and to each other; more songs use the words of line 1.
    song = np.arange(4)
    found = cliche.families(pairs((0, 1), (0, 2), (0, 3), (1, 2), (1, 3)), song, song, 1, np.ones(4, dtype=bool), np.array([1, 9, 1, 1]))
    assert found[0][0] == 1 and set(found[0][1]) == {0, 1, 2, 3}
    lines = pd.DataFrame({"text": ["I love you!!", "I love you", "I love you", "Go"], "match_key": ["i love you"] * 3 + ["go"]})
    assert cliche.usual_spelling(lines).tolist() == [False, True, False, True]
