"""Place every distinct line on a plane so that similar lines sit together. Positions are only for looking at, never for scoring.

    python -m pipeline.layout            place new lines into the saved layout (or build it when there is none)
    python -m pipeline.layout --rebuild  a new layout; region names must then be reviewed again

The saved layout is data/work/layout.parquet. On a machine without it, positions are read back from the site's data.
"""
import sys

import numpy as np
import pandas as pd

from pipeline import config, embed
from pipeline.similarity import device


def nearest(queries, vectors, k):
    """The k most similar rows of `vectors` for each query: (indexes, cosine distances)."""
    import torch

    base = torch.tensor(vectors, device=device())
    indexes, distances = [], []
    for start in range(0, len(queries), config.BLOCK):
        top = (torch.tensor(queries[start : start + config.BLOCK], device=device()) @ base.T).topk(k)
        indexes.append(top.indices.cpu().numpy())
        distances.append((1 - top.values).clamp(min=0).cpu().numpy())
    return np.concatenate(indexes), np.concatenate(distances)


def pull_in(places):
    """Bring the few far-off points closer, so that they do not shrink the rest of the map. Order from the middle is kept."""
    middle = np.median(places, axis=0)
    away = places - middle
    distance = np.linalg.norm(away, axis=1)
    edge = np.percentile(distance, 99)
    far = distance > edge
    away[far] *= ((edge * (1 + 0.25 * np.log(distance[far] / edge))) / distance[far])[:, None]
    return middle + away


def build(vectors):
    import umap
    from sklearn.decomposition import PCA

    # Without the direction all lines have in common, their differences stand out.
    vectors = vectors - vectors.mean(axis=0)
    vectors /= np.linalg.norm(vectors, axis=1, keepdims=True)
    indexes, distances = nearest(vectors, vectors, config.UMAP_NEIGHBORS)
    # A line is its own nearest neighbour; rounding can put an equal one first.
    indexes[:, 0], distances[:, 0] = np.arange(len(vectors)), 0
    start = PCA(2, random_state=config.SEED).fit_transform(vectors)
    start = (start / start.std(axis=0)[0]).astype(np.float32)
    model = umap.UMAP(
        n_neighbors=config.UMAP_NEIGHBORS, min_dist=config.UMAP_MIN_DIST, n_epochs=config.UMAP_EPOCHS, metric="cosine",
        init=start, random_state=config.SEED, precomputed_knn=(indexes, distances, None), low_memory=True,
    )
    return pull_in(model.fit_transform(vectors))


def from_site():
    """Positions of the last published layout, scaled back to layout units."""
    from pipeline.export import read_points

    if not (config.SITE_DATA / "points.bin").exists():
        return None
    return read_points()


def main():
    lines = pd.read_parquet(config.LINES_PARQUET)
    keys = np.sort(lines["match_key"].unique().astype(str))
    vectors = embed.load("main", keys).astype(np.float32)
    saved = None
    if "--rebuild" not in sys.argv:
        saved = pd.read_parquet(config.LAYOUT_PARQUET) if config.LAYOUT_PARQUET.exists() else from_site()
    if saved is None:
        places = build(vectors)
        print(f"placed {len(keys)} lines afresh")
    else:
        where = pd.Series(np.arange(len(saved)), index=saved["match_key"]).reindex(keys).to_numpy()
        new = np.isnan(where)
        places = np.empty((len(keys), 2), dtype=np.float32)
        places[~new] = saved[["x", "y"]].to_numpy()[where[~new].astype(int)]
        if new.any():
            # A new line goes to the middle of its five nearest placed lines; the median ignores one far-off neighbour.
            indexes, _ = nearest(vectors[new], vectors[~new], 5)
            places[new] = np.median(places[~new][indexes], axis=1)
        print(f"kept {int((~new).sum())} places, added {int(new.sum())}")
    pd.DataFrame({"match_key": keys, "x": places[:, 0], "y": places[:, 1]}).to_parquet(config.LAYOUT_PARQUET, index=False)


if __name__ == "__main__":
    main()
