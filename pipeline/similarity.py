"""Find every pair of similar lines in different songs, and which songs are versions of one another.

    python -m pipeline.similarity [main|check]

Every line is compared with every other, on the GPU when there is one. Nothing is approximated and no cap is set on how
many similar lines one line can have.
"""
import re
import sys

import numpy as np
import pandas as pd

from pipeline import config, embed

AFTER_SONG_NAME = re.compile(r"\s*[(\[].*?[)\]]")


def device():
    import torch

    return "mps" if torch.backends.mps.is_available() else "cpu"


def title_keys(title):
    """The names a title goes by: without bracketed parts, and each side of a double A-side on its own."""
    keys = set()
    for side in title.split("/"):
        key = re.sub(r"[^\w]+", " ", AFTER_SONG_NAME.sub("", side).casefold().replace("’", "").replace("'", "")).strip()
        key = key or re.sub(r"[^\w]+", " ", side.casefold()).strip()
        if key:
            keys.add(key)
    return keys


def same_title_pairs(songs):
    """Pairs of song indexes (both ways) whose titles match."""
    by_title = {}
    for i, title in enumerate(songs["title"]):
        for key in title_keys(title):
            by_title.setdefault(key, set()).add(i)
    return {(a, b) for group in by_title.values() for a in group for b in group if a != b}


def works(lines, song_count):
    """A work number per song: songs sharing 30% or more of the shorter one's lines are one work.

    `lines` needs `song` (index) and `match_key`.
    """
    sizes = lines.groupby("song")["match_key"].nunique()
    shared = {}
    for _, group in lines.drop_duplicates(["song", "match_key"]).groupby("match_key")["song"]:
        members = sorted(group)
        for i, a in enumerate(members):
            for b in members[i + 1 :]:
                shared[a, b] = shared.get((a, b), 0) + 1
    parent = list(range(song_count))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for (a, b), count in shared.items():
        if count >= config.COVER_MIN_LINES and count >= config.COVER_SHARED_LINES * min(sizes[a], sizes[b]):
            parent[root(b)] = root(a)
    return np.array([root(i) for i in range(song_count)])


def random_pair_threshold(vectors, rate=config.RANDOM_PAIR_RATE):
    """The similarity that only `rate` of random pairs of lines reach."""
    import torch

    rng = np.random.default_rng(config.SEED)
    rows = rng.choice(len(vectors), min(config.RANDOM_PAIR_SAMPLE, len(vectors)), replace=False)
    sample = torch.tensor(vectors[rows].astype(np.float32), device=device())
    # A histogram instead of a sort: 288 million pairs, exact to 0.0005.
    counts = np.zeros(4001)
    for start in range(0, len(sample), 2000):
        block = (sample[start : start + 2000] @ sample.T).cpu().numpy()
        above = np.triu(np.ones(block.shape, dtype=bool), k=start + 1)
        counts += np.histogram(block[above], bins=4001, range=(-1.00025, 1.00025))[0]
    share_at_or_above = counts[::-1].cumsum()[::-1] / counts.sum()
    return float(np.linspace(-1, 1, 4001)[np.argmax(share_at_or_above <= rate)])


def similar_pairs(vectors, threshold):
    """All (line, other line, similarity) at or above the threshold, both ways round, a line with itself left out."""
    import torch

    everything = torch.tensor(vectors.astype(np.float32), device=device())
    left, right, scores = [], [], []
    for start in range(0, len(vectors), config.BLOCK):
        block = everything[start : start + config.BLOCK] @ everything.T
        hits = (block >= threshold).nonzero()
        scores.append(block[hits[:, 0], hits[:, 1]].cpu().numpy())
        hits = hits.cpu().numpy()
        left.append(hits[:, 0] + start)
        right.append(hits[:, 1])
    pairs = pd.DataFrame({"line": np.concatenate(left).astype(np.int32), "other": np.concatenate(right).astype(np.int32), "similarity": np.concatenate(scores).astype(np.float32)})
    return pairs[pairs["line"] != pairs["other"]].reset_index(drop=True)


def between_songs(pairs, song_of_line, work, same_title):
    """Only pairs whose songs are different works with different titles."""
    a, b = song_of_line[pairs["line"]], song_of_line[pairs["other"]]
    keep = work[a] != work[b]
    if same_title:
        n = len(work)
        banned = np.array([x * n + y for x, y in same_title])
        keep &= ~np.isin(a.astype(np.int64) * n + b, banned)
    return pairs[keep].reset_index(drop=True)


def load_songs_and_lines():
    """Songs and lines with their index numbers, the same in every step."""
    songs = pd.read_csv(config.SONGS_CSV, keep_default_na=False)
    lines = pd.read_parquet(config.LINES_PARQUET)
    lines["song"] = lines["song_id"].map(pd.Series(songs.index, index=songs["song_id"])).astype(int)
    return songs, lines


def pairs_path(model):
    return config.WORK / f"pairs-{model}.parquet"


def main():
    songs, lines = load_songs_and_lines()
    song_of_line = lines["song"].to_numpy()
    work = works(lines, len(songs))
    np.save(config.WORK / "works.npy", work)
    same_title = same_title_pairs(songs)
    thresholds = {}
    for model in sys.argv[1:] or config.MODELS:
        vectors = embed.load(model, lines["match_key"])
        thresholds[model] = threshold = random_pair_threshold(vectors)
        pairs = similar_pairs(vectors, threshold)
        within = pairs[song_of_line[pairs["line"]] == song_of_line[pairs["other"]]]
        between = between_songs(pairs, song_of_line, work, same_title)
        within.to_parquet(config.WORK / f"pairs-within-{model}.parquet", index=False)
        between.to_parquet(pairs_path(model), index=False)
        pd.Series({"threshold": threshold}).to_json(config.WORK / f"threshold-{model}.json")
        print(f"{model}: similar means {threshold:.3f} or more; {len(between) // 2} pairs between songs, {len(within) // 2} within")
    print(f"{len(songs) - len(np.unique(work))} songs are versions of another")


if __name__ == "__main__":
    main()
