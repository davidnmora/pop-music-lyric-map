import numpy as np

from pipeline.export import spread_out
from pipeline.layout import pull_in


def test_far_points_come_closer_but_stay_outermost():
    places = np.random.default_rng(0).normal(size=(1000, 2))
    places[0] = [80, 0]
    pulled = pull_in(places.copy())
    distance = np.linalg.norm(pulled - np.median(places, axis=0), axis=1)
    assert distance.argmax() == 0 and distance[0] < 10
    assert np.allclose(pulled[1:900][np.linalg.norm(places[1:900], axis=1) < 1.5], places[1:900][np.linalg.norm(places[1:900], axis=1) < 1.5])


def test_same_words_fan_out_from_their_place():
    places = spread_out(np.zeros((4, 2)), np.array([0, 0, 1, 0]))
    assert (places[0] == 0).all() and (places[2] == 0).all()
    assert len(np.unique(places.round(6), axis=0)) == 3
