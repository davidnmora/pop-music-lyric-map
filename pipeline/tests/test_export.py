import gzip

import numpy as np
import pandas as pd

from pipeline.export import points_order, similar_files


def test_texts_are_stored_once_and_out_of_song_order():
    lines = pd.DataFrame({"text": [f"line {i}" for i in range(300)] + ["line 5"], "song": [0] * 300 + [1]})
    order, point_of_line, per_text, texts = points_order(lines)
    assert len(texts) == 300 and per_text.sum() == 301 and per_text.max() == 2
    # Every point leads back to its own text.
    assert (np.repeat(texts, per_text)[point_of_line] == lines["text"].to_numpy()).all()
    assert not (np.diff(point_of_line[:300]) == 1).any() or (np.diff(point_of_line[:300]) == 1).mean() < 0.05


def test_similar_files_can_be_read_back(tmp_path):
    pairs = pd.DataFrame({"line": [0, 0, 1, 2], "other": [1, 2, 0, 0], "similarity": [0.8, 0.9, 0.8, 0.9]})
    similar_files(pairs, np.array([7, 8, 9]), np.array([0, 1, 1]), 2, tmp_path / "similar")
    data = np.frombuffer(gzip.decompress((tmp_path / "similar" / "0.bin").read_bytes()), "<u4")
    n = data[0]
    ids, offsets, others = data[1 : 1 + n], data[1 + n : 2 + 2 * n], data[2 + 2 * n :]
    assert ids.tolist() == [7, 8, 9]
    assert others[offsets[0] : offsets[1]].tolist() == [9, 8]
