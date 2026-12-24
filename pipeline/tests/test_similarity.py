import numpy as np
import pandas as pd

from pipeline import config
from pipeline.similarity import between_songs, random_pair_threshold, same_title_pairs, similar_pairs, title_keys, works


def test_title_keys_split_double_a_sides_and_drop_brackets():
    assert title_keys("Why/Lonely Boy") == {"why", "lonely boy"}
    assert title_keys("Hold On (Remix)") == title_keys("HOLD ON!") == {"hold on"}
    assert title_keys("(Everything)") == {"everything"}


def test_same_title_pairs_go_both_ways():
    songs = pd.DataFrame({"title": ["Why", "Why/Lonely Boy", "Stay"]})
    assert same_title_pairs(songs) == {(0, 1), (1, 0)}


def test_songs_sharing_a_third_of_the_shorter_one_are_one_work():
    lines = pd.DataFrame({"song": [0] * 6 + [1] * 12 + [2] * 6, "match_key": list("abcdef") + list("abcdghijklmn") + list("auvwxy")})
    work = works(lines, 3)
    assert work[0] == work[1] != work[2]


def test_threshold_is_the_similarity_the_given_share_of_pairs_reaches():
    vectors = np.random.default_rng(0).normal(size=(1500, 16)).astype(np.float32)
    vectors /= np.linalg.norm(vectors, axis=1, keepdims=True)
    threshold = random_pair_threshold(vectors, rate=0.01)
    sims = (vectors @ vectors.T)[np.triu_indices(1500, 1)]
    assert abs((sims >= threshold).mean() - 0.01) < 0.0005


def test_similar_pairs_match_a_plain_comparison_across_blocks(monkeypatch):
    monkeypatch.setattr(config, "BLOCK", 7)
    vectors = np.random.default_rng(1).normal(size=(40, 4)).astype(np.float32)
    vectors /= np.linalg.norm(vectors, axis=1, keepdims=True)
    sims = vectors @ vectors.T
    expected = {(i, j) for i in range(40) for j in range(40) if i != j and sims[i, j] >= 0.7}
    pairs = similar_pairs(vectors, 0.7)
    assert set(zip(pairs["line"], pairs["other"])) == expected


def test_between_songs_leaves_out_covers_same_titles_and_the_song_itself():
    # Songs 0 and 1 are one work, 0 and 2 share a title, 3 is unrelated. One line each, plus a second line in song 0.
    song_of_line = np.array([0, 1, 2, 3, 0])
    pairs = pd.DataFrame({"line": [0, 0, 0, 0], "other": [1, 2, 3, 4], "similarity": 1.0})
    kept = between_songs(pairs, song_of_line, np.array([0, 0, 2, 3]), {(0, 2), (2, 0)})
    assert kept["other"].tolist() == [3]
