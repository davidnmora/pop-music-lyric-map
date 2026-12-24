"""Work out every figure the story quotes, so that its text never falls behind the data (web/public/data/story.json).

    python -m pipeline.story

The phrases it visits are chosen here by hand, as their words (match_key). If a data refresh removes one, the build stops.
"""
import sys

import numpy as np
import pandas as pd

from pipeline import cliche, config
from pipeline.export import dump, points_order
from pipeline.similarity import load_songs_and_lines, pairs_path

PHRASES = {"love": "i love you", "eyes": "i can see it in your eyes", "letgo": "i'll never let you go", "night": "all night long"}
LEADERS = 6


def phrase_figures(line, count, lines, pairs, year, debut, point_of_line):
    """A line and every similar one: in how many songs (covers once), in which first, and in what share of each decade's hits."""
    song = lines["song"].to_numpy()
    mine = pairs[pairs["line"] == line].sort_values("similarity", ascending=False)["other"].to_numpy()
    members = np.concatenate([[line], mine])
    songs = np.unique(song[members])
    first = members[np.argmin(debut[song[members]])]
    # The other wordings, those in most songs first.
    wordings = lines.iloc[mine].assign(line=mine).query("match_key != @lines['match_key'][@line]").groupby("match_key").agg(line=("line", "first"), songs=("song", "nunique"))
    top = wordings.sort_values(["songs", "line"], ascending=[False, True]).index[:6]
    usual = lines[cliche.usual_spelling(lines)]
    variants = pd.Series(usual.index, index=usual["match_key"])[top].to_numpy()
    decades = []
    for decade in range(1960, int(year.max()) // 10 * 10 + 10, 10):
        decades.append([decade, round(100 * float(np.isin(np.flatnonzero(year // 10 * 10 == decade), songs).mean()), 1)])
    return {
        "point": int(point_of_line[line]), "exact": int((lines["match_key"] == lines["match_key"][line]).sum()), "songs": count + 1,
        "variants": point_of_line[variants].tolist(), "decades": decades,
        "first": {"point": int(point_of_line[first]), "song": int(song[first]), "year": int(year[song[first]])},
    }


def main():
    songs, lines = load_songs_and_lines()
    line_scores = pd.read_parquet(config.SCORES_DIR / "lines.parquet")
    scores = pd.read_parquet(config.SCORES_DIR / "songs.parquet")
    pairs = pd.read_parquet(pairs_path("main"))
    debut, year = pd.to_datetime(songs["chart_debut"]).to_numpy(), scores["year"].to_numpy()
    point_of_line = points_order(lines)[1]
    counts, song = line_scores["count_main"].to_numpy(), lines["song"].to_numpy()

    phrases = {}
    for key, words in PHRASES.items():
        candidates = np.flatnonzero((lines["match_key"] == words).to_numpy())
        if not len(candidates):
            sys.exit(f"No song has the line '{words}' any more: choose another in pipeline/story.py.")
        line = int(candidates[np.argmax(counts[candidates])])
        phrases[key] = phrase_figures(line, int(counts[line]), lines, pairs, year, debut, point_of_line)

    top = scores.sort_values("commonness_rank").head(LEADERS)
    example = top.index[0]
    own = np.flatnonzero((song == example) & line_scores["scored_main"].to_numpy())
    own = own[np.argsort(-counts[own], kind="stable")]
    ranked = scores["commonness_rank"].notna().to_numpy()
    words = line_scores.groupby("song")["word_count"].mean().reindex(range(len(songs))).to_numpy()
    samples = np.load(config.WORK / "ranks-commonness.npy").reshape(-1, int(ranked.sum()))
    by_decade = scores[ranked & (year >= 1960)].groupby(scores["year"] // 10 * 10)["commonness_main"].mean()
    dump("story.json", {
        "phrases": phrases,
        "example": {"song": int(example), "top": point_of_line[own[:4]].tolist(), "low": point_of_line[own[-2:]].tolist()},
        "leaders": [{"song": int(i), "low": int(r.commonness_rank_low), "high": int(r.commonness_rank_high)} for i, r in top.iterrows()],
        "words": {"leaders": round(float(words[(scores["commonness_rank"] <= 50).to_numpy()].mean()), 1), "all": round(float(words[ranked].mean()), 1)},
        "winners": len(np.unique(samples.argmin(axis=1))), "resamples": len(samples),
        "decades": [[int(d), round(float(v), 2)] for d, v in by_decade.items()],
        "wordsByDecade": [[int(d), round(float(v), 1)] for d, v in pd.Series(words[ranked & (year >= 1960)]).groupby(year[ranked & (year >= 1960)] // 10 * 10).mean().items()],
        "unshared": round(100 * float((counts == 0).mean())),
    })


if __name__ == "__main__":
    main()
