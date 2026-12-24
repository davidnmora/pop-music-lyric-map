"""Score lines and songs: how many other songs say it, is it a stock phrase, was it one already, and how sure is that.

    python -m pipeline.cliche

Definitions are in PLAN.md, "How cliche is measured". Writes data/work/scores/{lines,songs,families,family_lines}.parquet.
"""
import json
from functools import lru_cache

import numpy as np
import pandas as pd

from pipeline import config
from pipeline.similarity import load_songs_and_lines, pairs_path


def other_song_counts(pairs, song_of_line, work):
    """Per line, how many other works have a similar line."""
    other_work = work[song_of_line[pairs["other"]]]
    seen = pd.DataFrame({"line": pairs["line"], "work": other_work}).drop_duplicates()
    return np.bincount(seen["line"], minlength=len(song_of_line))


def merge_near_identical(within, song_of_line, counts):
    """True for the lines that count for their song's score: a line similar to a more shared one of its song is dropped."""
    neighbours = within.groupby("line")["other"].agg(list)
    keep = np.ones(len(song_of_line), dtype=bool)
    involved = neighbours.index.to_numpy()
    for line in involved[np.lexsort((involved, -counts[involved]))]:
        if keep[line]:
            others = [o for o in neighbours[line] if (counts[o], -o) < (counts[line], -line)]
            keep[others] = False
    return keep


@lru_cache(maxsize=None)
def ordinariness_of_word(word):
    from wordfreq import zipf_frequency

    # Sung spellings count as the word they stand for: lovin' is loving.
    return max(zipf_frequency(word, "en"), zipf_frequency(word[:-1] + "g", "en") if word.endswith("in'") else 0)


def line_ordinariness(match_keys):
    """How common a line's words are in everyday English: the mean Zipf frequency (about 1 rare, 7 'the')."""
    return np.array([np.mean([ordinariness_of_word(w) for w in key.split()]) for key in match_keys])


def expected_log_count(log_count, word_count, ordinariness, fit):
    """The mean log(1 + count) of lines with the same length and equally ordinary words, learned from the `fit` lines."""
    length = np.digitize(word_count, [4, 5, 6, 7, 8, 9, 11, 14])
    ordinary = np.zeros(len(log_count), dtype=int)
    for value in np.unique(length):
        here = length == value
        edges = np.quantile(ordinariness[here & fit], np.linspace(0, 1, config.ORDINARINESS_BINS + 1)[1:-1]) if (here & fit).any() else []
        ordinary[here] = np.digitize(ordinariness[here], edges)
    cell = length * config.ORDINARINESS_BINS + ordinary
    totals = np.bincount(cell[fit], log_count[fit], minlength=cell.max() + 1)
    return (totals / np.maximum(1, np.bincount(cell[fit], minlength=cell.max() + 1)))[cell]


def song_means(values, song, songs, weights=None):
    weights = np.ones(len(values)) if weights is None else weights
    with np.errstate(invalid="ignore"):
        return np.bincount(song, values * weights, minlength=songs) / np.bincount(song, weights, minlength=songs)


def ranks(scores):
    """1 for the highest score."""
    order = np.argsort(-scores, kind="stable")
    out = np.empty(len(scores), dtype=int)
    out[order] = np.arange(1, len(scores) + 1)
    return out


def resampled_ranks(values, song, songs, rng):
    """The rank of every song in each resample of its own lines."""
    out = np.empty((config.RESAMPLES, songs), dtype=np.int32)
    order = np.argsort(song, kind="stable")
    values, song = values[order], song[order]
    sizes = np.bincount(song, minlength=songs)
    starts = np.concatenate([[0], sizes.cumsum()[:-1]])
    for i in range(config.RESAMPLES):
        drawn = starts[song] + (rng.random(len(song)) * sizes[song]).astype(int)
        out[i] = ranks(song_means(values[drawn], song, songs))
    return out


def said_earlier(pairs, song_of_line, debut):
    """True for each line that a song charting earlier already had."""
    earlier = debut[song_of_line[pairs["other"]]] < debut[song_of_line[pairs["line"]]]
    return np.bincount(pairs["line"][earlier], minlength=len(song_of_line)) > 0


def usual_spelling(lines):
    """True for one line per wording: the spelling most songs use, the shorter one on a tie."""
    table = pd.DataFrame({"key": lines["match_key"], "uses": lines.groupby("text")["text"].transform("size"), "length": lines["text"].str.len()})
    first = table.sort_values(["uses", "length"], ascending=[False, True], kind="stable").drop_duplicates("key").index
    return lines.index.isin(first)


def families(pairs, song_of_line, work, limit, eligible, wording_songs):
    """Greedy families: the line shared by most songs and every line similar to it, then again with what is left.

    Of lines shared by nearly as many (80%), the wording most songs use stands for the family.
    Returns [(exemplar line, member lines, works)]. Only `eligible` lines can be exemplars.
    """
    import heapq

    order = np.argsort(pairs["line"].to_numpy(), kind="stable")
    line, other = pairs["line"].to_numpy()[order], pairs["other"].to_numpy()[order]
    n = len(song_of_line)
    starts = np.searchsorted(line, np.arange(n + 1))
    free = np.ones(n, dtype=bool)

    def size(i):
        members = other[starts[i] : starts[i + 1]]
        members = members[free[members]]
        return members, len(np.unique(work[song_of_line[members]]))

    heap = [(-(starts[i + 1] - starts[i]), i) for i in np.flatnonzero(eligible) if starts[i + 1] > starts[i]]
    heapq.heapify(heap)
    found = []
    while heap and len(found) < limit:
        _, i = heapq.heappop(heap)
        if not free[i]:
            continue
        members, works_count = size(i)
        # The first bound is the number of pairs, never below the number of works; push the true size back if it fell.
        if heap and -works_count > heap[0][0]:
            heapq.heappush(heap, (-works_count, i))
            continue
        rivals = [m for m in members if eligible[m] and wording_songs[m] > wording_songs[i] and size(m)[1] >= 0.8 * works_count]
        if rivals:
            i = max(rivals, key=lambda m: (wording_songs[m], -m))
            members = size(i)[0]
        members = np.concatenate([[i], members])
        free[members] = False
        found.append((int(i), members, len(np.unique(work[song_of_line[members]]))))
    return found


def rankable(songs, lines, keep):
    """Songs that get a rank: English, long enough, and not a double A-side."""
    song = lines["song"].to_numpy()
    double = set(pd.read_csv(config.DOUBLE_SIDES_CSV)["song_id"]) if config.DOUBLE_SIDES_CSV.exists() else set()
    return (
        (songs["language"] == "english").to_numpy()
        & (np.bincount(song, minlength=len(songs)) >= config.MIN_LINES_TO_RANK)
        & (np.bincount(song[keep], minlength=len(songs)) >= config.MIN_IDEAS_TO_RANK)
        & ~songs["song_id"].isin(double).to_numpy()
    )


def main():
    songs, lines = load_songs_and_lines()
    song = lines["song"].to_numpy()
    work = np.load(config.WORK / "works.npy")
    debut = pd.to_datetime(songs["chart_debut"]).to_numpy()
    year = pd.DatetimeIndex(debut).year.to_numpy()
    word_count = lines["match_key"].str.split().str.len().to_numpy()
    ordinariness = line_ordinariness(lines["match_key"])
    english = (songs["language"] == "english").to_numpy()[song]
    song_table = pd.DataFrame({"song_id": songs["song_id"], "year": year, "work": work})
    line_table = pd.DataFrame({"song": song, "word_count": word_count, "ordinariness": ordinariness})
    rank_samples = {"commonness": [], "stock_phrase_score": []}
    counts_by_model, keep_by_model, eligible = {}, {}, None
    for model in config.MODELS:
        pairs = pd.read_parquet(pairs_path(model))
        within = pd.read_parquet(config.WORK / f"pairs-within-{model}.parquet")
        counts_by_model[model] = other_song_counts(pairs, song, work)
        keep_by_model[model] = merge_near_identical(within, song, counts_by_model[model])
        ok = rankable(songs, lines, keep_by_model[model])
        eligible = ok if eligible is None else eligible & ok
    number = np.full(len(songs), -1)
    number[eligible] = np.arange(eligible.sum())
    for model in config.MODELS:
        log_count = np.log1p(counts_by_model[model])
        above = log_count - expected_log_count(log_count, word_count, ordinariness, english)
        line_table[f"count_{model}"], line_table[f"scored_{model}"] = counts_by_model[model], keep_by_model[model]
        line_table[f"stock_{model}"] = above
        used = keep_by_model[model] & eligible[song]
        rng = np.random.default_rng(config.SEED)
        for name, values in (("commonness", log_count), ("stock_phrase_score", above)):
            song_table[f"{name}_{model}"] = np.where(eligible, song_means(np.where(used, values, 0), song, len(songs), used.astype(float)), np.nan)
            rank_samples[name].append(resampled_ranks(values[used], number[song[used]], int(eligible.sum()), rng))
    for name, samples in rank_samples.items():
        np.save(config.WORK / f"ranks-{name}.npy", np.stack(samples))
        pooled = np.concatenate(samples)
        low, middle, high = np.percentile(pooled, [config.RANK_RANGE[0], 50, config.RANK_RANGE[1]], axis=0)
        for column, values in (("low", low), ("middle", middle), ("high", high)):
            song_table.loc[eligible, f"{name}_rank_{column}"] = values
        # The published order: the middle rank over both models, ties by the mean rank.
        song_table.loc[eligible, f"{name}_rank"] = ranks(-middle - 1e-6 * pooled.mean(axis=0))
    main_pairs = pd.read_parquet(pairs_path("main"))
    line_table["said_earlier"] = said_earlier(main_pairs, song, debut)
    earlier_lines = np.bincount(song, line_table["said_earlier"], minlength=len(songs))
    song_table["earlier_lines"] = np.where(year >= config.EARLIER_FROM_YEAR, earlier_lines, np.nan)

    wording_songs = lines.groupby("match_key")["song"].transform("nunique").to_numpy()
    # Naming a family can cost it a few songs, so the order is settled at the end.
    found = families(main_pairs, song, work, config.FAMILIES, english & usual_spelling(lines) & (wording_songs >= config.FAMILY_MIN_SONGS), wording_songs)
    found.sort(key=lambda f: -f[2])
    family_table = pd.DataFrame([(i, exemplar, len(members), count) for i, (exemplar, members, count) in enumerate(found)], columns=["family", "exemplar", "lines", "songs"])
    family_table["stock"] = line_table["stock_main"].to_numpy()[family_table["exemplar"]]
    family_lines = pd.DataFrame({"line": np.concatenate([m for _, m, _ in found]), "family": np.repeat(np.arange(len(found)), [len(m) for _, m, _ in found])})

    config.SCORES_DIR.mkdir(parents=True, exist_ok=True)
    for name, table in (("lines", line_table), ("songs", song_table), ("families", family_table), ("family_lines", family_lines)):
        table.to_parquet(config.SCORES_DIR / f"{name}.parquet", index=False)
    print(json.dumps({"ranked songs": int(eligible.sum()), "families": len(found)}))


if __name__ == "__main__":
    main()
