"""Write data/build/report.md: counts, how stable the scores are, and what changed since the last build.

    python -m pipeline.report
"""
import json

import numpy as np
import pandas as pd

from pipeline import cliche, config, judge
from pipeline.similarity import load_songs_and_lines

NUMBERS = config.BUILD / "numbers.json"  # what the next build is compared with


def split_half_reliability(values, song, songs):
    """How well half of a song's lines predict the other half, corrected to full length (Spearman-Brown)."""
    rng = np.random.default_rng(config.SEED)
    order = np.lexsort((rng.random(len(song)), song))
    nth = np.empty(len(song), dtype=int)
    nth[order] = np.arange(len(song)) - np.searchsorted(song[order], song[order])
    halves = [cliche.song_means(values[nth % 2 == h], song[nth % 2 == h], songs) for h in (0, 1)]
    r = np.corrcoef(*halves)[0, 1]
    return 2 * r / (1 + r)


def main():
    songs, lines = load_songs_and_lines()
    line_scores = pd.read_parquet(config.SCORES_DIR / "lines.parquet")
    scores = pd.read_parquet(config.SCORES_DIR / "songs.parquet")
    ranked = scores["commonness_rank"].notna().to_numpy()
    song = lines["song"].to_numpy()
    numbers = {
        "songs with lines": int(lines["song"].nunique()), "lines": len(lines), "ranked songs": int(ranked.sum()),
        "songs that are versions of another": int(len(songs) - scores["work"].nunique()),
        "lines no other song shares, %": round(100 * float((line_scores["count_main"] == 0).mean()), 1),
    }
    for model in config.MODELS:
        numbers[f"similarity threshold, {config.MODELS[model].split('/')[1]}"] = round(json.loads((config.WORK / f"threshold-{model}.json").read_text())["threshold"], 3)
    tests = {}
    for name in ("commonness", "stock_phrase_score"):
        table = scores[ranked]
        main_score, check_score = table[f"{name}_main"], table[f"{name}_check"]
        used = line_scores["scored_main"].to_numpy() & ranked[song]
        values = np.log1p(line_scores["count_main"]) if name == "commonness" else line_scores["stock_main"]
        number = np.cumsum(ranked) - 1
        samples = np.load(config.WORK / f"ranks-{name}.npy")
        tests[name] = {
            "same ranking from both models (rank correlation)": round(float(main_score.corr(check_score, method="spearman")), 2),
            "songs in both models' top 50": len(set(main_score.nlargest(50).index) & set(check_score.nlargest(50).index)),
            "half a song against its other half (reliability)": round(float(split_half_reliability(values.to_numpy()[used], number[song[used]], int(ranked.sum()))), 2),
            "different winners in 200 resamples, per model": " and ".join(str(len(np.unique(s.argmin(axis=1)))) for s in samples),
        }
    numbers["rank correlation of the two measures"] = round(float(scores["commonness_main"].corr(scores["stock_phrase_score_main"], method="spearman")), 2)
    judged = judge.agreement()

    before = json.loads(NUMBERS.read_text()) if NUMBERS.exists() else {}
    out = ["# Build report", "", "Written by `make report`. Lyric lines are not quoted beyond the most shared phrases.", "", "| | Now | Last build |", "|---|---|---|"]
    out += [f"| {k} | {v} | {before.get(k, '')} |" for k, v in numbers.items()]
    out += ["", "## How stable are the scores?", "", "| Test | Shared lines (`commonness`) | Stock phrases (`stock_phrase_score`) |", "|---|---|---|"]
    out += [f"| {k} | {v} | {tests['stock_phrase_score'][k]} |" for k, v in tests["commonness"].items()]
    if judged:
        out += [
            "", "## Against the judged pairs", "", "| | |", "|---|---|",
            f"| Song pairs agreeing with shared lines | {judged['common']} of {judged['pairs']} |",
            f"| Song pairs agreeing with stock phrases | {judged['stock']} of {judged['pairs']} |",
            f"| Line pairs above the threshold judged similar | {judged['precision']}% |",
            f"| Judged similar pairs that are above the threshold | {judged['recall']}% |",
        ]
    for name, title in (("commonness", "Shared lines"), ("stock_phrase_score", "Stock phrases")):
        out += ["", f"## {title}: the top 25", "", "| Rank | Range | Song | Credit | Year |", "|---|---|---|---|---|"]
        for i, r in scores.sort_values(f"{name}_rank").head(25).iterrows():
            out.append(f"| {int(r[f'{name}_rank'])} | {int(r[f'{name}_rank_low'])} to {int(r[f'{name}_rank_high'])} | {songs['title'][i]} | {songs['credit'][i]} | {int(r['year'])} |")
    families = pd.read_parquet(config.SCORES_DIR / "families.parquet")
    out += ["", "## The most shared phrases", "", "| Songs | Phrase |", "|---|---|"]
    out += [f"| {f.songs} | {lines['text'][f.exemplar]} |" for f in families.head(40).itertuples()]
    config.BUILD.mkdir(parents=True, exist_ok=True)
    (config.BUILD / "report.md").write_text("\n".join(out) + "\n")
    NUMBERS.write_text(json.dumps(numbers, indent=1))


if __name__ == "__main__":
    main()
