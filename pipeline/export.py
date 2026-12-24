"""Write the site's data to web/public/data/. The formats are described in README.md, "Site data".

    python -m pipeline.export

Every distinct text is stored once, in an order shuffled across all songs, and a song's points follow that order. So no
song's lines can be read in sequence, and repeats within a song are gone.
"""
import gzip
import json
import shutil

import numpy as np
import pandas as pd

from pipeline import config, judge, regions
from pipeline.similarity import load_songs_and_lines, pairs_path

POINTS_VERSION = 1
GOLDEN_ANGLE = np.pi * (3 - np.sqrt(5))
SPREAD = 0.004  # distance between points with the same words, in layout units


def write_gz(path, data):
    # No time stamp, so the same data gives the same file.
    path.write_bytes(gzip.compress(data, 9, mtime=0))


def spread_out(places, group):
    """Points with the same words fan out around their shared place like seeds in a sunflower, the first in the middle."""
    nth = pd.Series(group).groupby(group).cumcount().to_numpy()
    radius, angle = SPREAD * np.sqrt(nth), GOLDEN_ANGLE * nth
    return places + np.stack([radius * np.cos(angle), radius * np.sin(angle)], axis=1)


def shuffled_text_ids(texts):
    """A text number per line, numbers being a seeded shuffle of the distinct texts; and the texts in that order."""
    distinct = np.sort(np.unique(texts.astype(str)))
    order = np.random.default_rng(config.SEED).permutation(len(distinct))
    number = np.empty(len(distinct), dtype=np.int64)
    number[order] = np.arange(len(distinct))
    return number[np.searchsorted(distinct, texts.astype(str))], distinct[order]


def points_order(lines):
    """The lines in point order; the point of each line; how many points each text has; and the texts."""
    text, texts = shuffled_text_ids(lines["text"].to_numpy())
    # Songs that share a text come in a seeded random order.
    order = np.lexsort((np.random.default_rng(config.SEED + 1).random(len(lines)), text))
    point_of_line = np.empty(len(lines), dtype=np.int64)
    point_of_line[order] = np.arange(len(lines))
    return order, point_of_line, np.bincount(text), texts


def pack_points(x, y, per_text, song, count, region):
    """Little-endian: uint32 version, texts, points; uint16 x, y, song, count (one per point); uint16 points per text; uint8 region."""
    header = np.array([POINTS_VERSION, len(per_text), len(x)], dtype="<u4").tobytes()
    return header + b"".join(np.asarray(a, dtype="<u2").tobytes() for a in (x, y, song, count, per_text)) + np.asarray(region, dtype="u1").tobytes()


def read_points():
    """match_key and position of every published line, from the site's own files."""
    from pipeline.lines import match_key

    raw = gzip.decompress((config.SITE_DATA / "points.bin").read_bytes())
    _, texts, points = np.frombuffer(raw, "<u4", 3)
    u2 = np.frombuffer(raw, "<u2", 4 * points + texts, 12)
    per_text = u2[4 * points :]
    text = np.repeat(np.arange(texts), per_text)
    words = gzip.decompress((config.SITE_DATA / "lines.bin").read_bytes()).decode().split("\n")
    bounds = json.loads((config.SITE_DATA / "meta.json").read_text())["bounds"]
    span = max(bounds[2] - bounds[0], bounds[3] - bounds[1])
    table = pd.DataFrame({"match_key": [match_key(words[t]) for t in text], "x": bounds[0] + u2[:points] / 65535 * span, "y": bounds[1] + u2[points : 2 * points] / 65535 * span})
    return table.drop_duplicates("match_key", ignore_index=True)


def similar_files(pairs, point_of_line, song_of_line, songs, folder):
    """Per 100 songs: uint32 n; n point ids; n + 1 offsets; the similar points of each, most similar first."""
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    line = pairs["line"].to_numpy()
    order = np.lexsort((-pairs["similarity"].to_numpy(), line))
    line, other = line[order], point_of_line[pairs["other"].to_numpy()[order]]
    starts = np.searchsorted(line, np.arange(len(song_of_line) + 1))
    total = 0
    for n in range(0, songs, config.SIMILAR_SONGS_PER_FILE):
        members = np.flatnonzero((song_of_line >= n) & (song_of_line < n + config.SIMILAR_SONGS_PER_FILE))
        members = members[starts[members + 1] > starts[members]]
        lists = [other[starts[i] : starts[i + 1]] for i in members]
        offsets = np.concatenate([[0], np.cumsum([len(x) for x in lists])])
        data = np.concatenate([[len(members)], point_of_line[members], offsets, *lists]).astype("<u4")
        path = folder / f"{n // config.SIMILAR_SONGS_PER_FILE}.bin"
        write_gz(path, data.tobytes())
        total += path.stat().st_size
    return total


def dump(name, value):
    (config.SITE_DATA / name).write_text(json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False))


def rounded(values, digits):
    return [None if pd.isna(v) else (int(v) if digits == 0 else round(float(v), digits)) for v in values]


def song_columns(songs, scores):
    """Columns, one entry per song, in the order points refer to them."""
    debut = pd.to_datetime(songs["chart_debut"])
    out = {
        "title": songs["title"].tolist(), "credit": songs["credit"].tolist(), "debut": songs["chart_debut"].tolist(),
        "time": rounded(debut.dt.year + (debut.dt.day_of_year - 1) / 366, 3), "peak": songs["peak_position"].tolist(),
        "language": ["" if v == "english" else v for v in songs["language"]],
    }
    out["score"] = rounded(scores["commonness_main"], 3)
    for column, name in (("rank", "rank"), ("rank_low", "low"), ("rank_high", "high")):
        out[name] = rounded(scores[f"commonness_{column}"], 0)
    out["earlier"] = rounded(scores["earlier_lines"], 0)
    return out


def main():
    songs, lines = load_songs_and_lines()
    line_scores = pd.read_parquet(config.SCORES_DIR / "lines.parquet")
    song_scores = pd.read_parquet(config.SCORES_DIR / "songs.parquet")
    layout = pd.read_parquet(config.LAYOUT_PARQUET).set_index("match_key")
    areas = regions.load()
    small, large = areas[areas["level"] == 2], areas[areas["level"] == 1]

    order, point_of_line, per_text, texts = points_order(lines)
    base = layout.loc[lines["match_key"], ["x", "y"]].to_numpy()
    keys = pd.factorize(lines["match_key"])[0]
    places = spread_out(base, keys)[order]
    low, high = places.min(axis=0), places.max(axis=0)
    span = float((high - low).max())
    grid = np.round((places - low) / span * 65535)
    region = regions.assign(base, small[["x", "y"]].to_numpy())[order]

    config.SITE_DATA.mkdir(parents=True, exist_ok=True)
    song = lines["song"].to_numpy()
    write_gz(config.SITE_DATA / "points.bin", pack_points(grid[:, 0], grid[:, 1], per_text, song[order], line_scores["count_main"].to_numpy()[order], region))
    write_gz(config.SITE_DATA / "lines.bin", "\n".join(texts).encode())

    dump("songs.json", song_columns(songs, song_scores))
    song_artists = pd.read_csv(config.SONG_ARTISTS_CSV, keep_default_na=False)
    names = pd.read_csv(config.ARTISTS_CSV, keep_default_na=False).set_index("artist_id")["name"]
    index = pd.Series(songs.index, index=songs["song_id"])
    has_lines = set(song)
    by_artist = song_artists.assign(song=song_artists["song_id"].map(index)).groupby("artist_id")["song"].agg(lambda s: sorted(set(s) & has_lines))
    by_artist = by_artist[by_artist.str.len() > 0]
    dump("artists.json", [[artist, names[artist], members] for artist, members in by_artist.items()])

    unit = lambda x, y: [round((x - low[0]) / span, 5), round((y - low[1]) / span, 5)]  # map units, 0 to 1
    dump("regions.json", {
        "large": [[r.name, *unit(r.x, r.y), r.lines] for r in large.itertuples(index=False)],
        "small": [[r.name, *unit(r.x, r.y), r.lines, int(r.parent)] for r in small.itertuples(index=False)],
    })

    families = pd.read_parquet(config.SCORES_DIR / "families.parquet")
    dump("families.json", [[int(point_of_line[f.exemplar]), int(f.songs), int(f.lines)] for f in families.itertuples()])
    bytes_similar = similar_files(pd.read_parquet(pairs_path("main")), point_of_line, song, len(songs), config.SITE_DATA / "similar")

    year = pd.to_datetime(songs["chart_debut"]).dt.year
    dump("meta.json", {
        "songs": len(has_lines), "ranked": int(song_scores["commonness_rank"].notna().sum()), "lines": len(lines), "texts": len(texts),
        "minYear": int(year.min()), "maxYear": int(year.max()), "lastDebut": songs["chart_debut"].max(),
        "bounds": [float(low[0]), float(low[1]), float(high[0]), float(high[1])],
        "similarSongsPerFile": config.SIMILAR_SONGS_PER_FILE,
        "judged": judge.agreement(),
        "threshold": json.loads((config.WORK / "threshold-main.json").read_text())["threshold"],
    })
    for path in sorted(config.SITE_DATA.glob("*.*")):
        raw = path.read_bytes()
        size = len(raw) if path.suffix == ".bin" else len(gzip.compress(raw))
        print(f"{path.name}: {size / 1e6:.2f} MB sent")
    print(f"similar/: {bytes_similar / 1e6:.1f} MB in {len(list((config.SITE_DATA / 'similar').iterdir()))} files")


if __name__ == "__main__":
    main()
