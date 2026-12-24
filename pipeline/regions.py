"""Divide the map into named regions at two levels. Centres and names are kept in data/curated/regions.csv.

    python -m pipeline.regions --rebuild   new centres (after a new layout); writes sample lines to name them from
    python -m pipeline.regions             check that every region has a name

A line belongs to the nearest level 2 centre, and that region to the nearest level 1 centre.
"""
import json
import sys

import numpy as np
import pandas as pd

from pipeline import config
from pipeline.similarity import load_songs_and_lines

SAMPLES = config.WORK / "region_samples.json"  # lyric lines, so not committed


def load():
    return pd.read_csv(config.REGIONS_CSV, keep_default_na=False)


def assign(places, centres):
    from scipy.spatial import cKDTree

    return cKDTree(centres).query(places)[1]


def rebuild():
    from sklearn.cluster import KMeans

    _, lines = load_songs_and_lines()
    layout = pd.read_parquet(config.LAYOUT_PARQUET)
    places = layout[["x", "y"]].to_numpy()
    counts = lines.assign(count=pd.read_parquet(config.SCORES_DIR / "lines.parquet")["count_main"]).groupby("match_key")["count"].max()
    counts = counts.reindex(layout["match_key"]).to_numpy()
    small = KMeans(config.REGION_COUNTS[2], random_state=config.SEED, n_init=3).fit(places)
    large = KMeans(config.REGION_COUNTS[1], random_state=config.SEED, n_init=10).fit(small.cluster_centers_, sample_weight=np.bincount(small.labels_))
    rng = np.random.default_rng(config.SEED)
    rows, samples = [], {}
    for level, centres in ((1, large.cluster_centers_), (2, small.cluster_centers_)):
        member = large.labels_[small.labels_] if level == 1 else small.labels_
        for i, (x, y) in enumerate(centres):
            rows.append((level, i, int(large.labels_[i]) if level == 2 else "", round(float(x), 3), round(float(y), 3), int((member == i).sum()), ""))
            inside = np.flatnonzero(member == i)
            shared = inside[np.argsort(-counts[inside], kind="stable")][:12]
            drawn = rng.choice(inside, 22, replace=False)
            samples[f"{level}.{i}"] = {"most_shared": layout["match_key"][shared].tolist(), "random": layout["match_key"][drawn].tolist()}
    pd.DataFrame(rows, columns=["level", "id", "parent", "x", "y", "lines", "name"]).to_csv(config.REGIONS_CSV, index=False)
    SAMPLES.write_text(json.dumps(samples, indent=1, ensure_ascii=False))
    print(f"{len(rows)} regions to name from {SAMPLES}")


def main():
    if "--rebuild" in sys.argv:
        rebuild()
    elif (load()["name"] == "").any():
        sys.exit("Some regions have no name: fill in data/curated/regions.csv.")


if __name__ == "__main__":
    main()
