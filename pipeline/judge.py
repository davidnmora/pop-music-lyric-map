"""The checkpoint: line pairs (similar or not) and song pairs (which is more cliche), judged without seeing any score.

    python -m pipeline.judge draw    draw the pairs (writes data/work/judge/; the scores go in a separate file)
    python -m pipeline.judge merge   combine the judges' answers into data/curated/judged_*.csv, by majority
    python -m pipeline.judge ask     judge them yourself in the terminal; your answers then replace the majority

A judge is a file data/work/judge/answers-{name}.json: {"lines": {"0": "y"}, "songs": {"0": "a"}}.
"""
import json
import sys
from collections import Counter

import numpy as np
import pandas as pd

from pipeline import config, embed
from pipeline.similarity import device, load_songs_and_lines

FOLDER = config.WORK / "judge"
RATES = [1e-4, 5e-5, 2.5e-5, 1.2e-5, 6e-6, 3e-6, 0]  # pairs are drawn from between each two, as shares of random pairs
PER_BAND = 17
SONG_PAIRS = 30


def draw_lines(rng):
    import torch

    _, lines = load_songs_and_lines()
    songs = pd.read_csv(config.SONGS_CSV, keep_default_na=False)
    lines = lines[(songs["language"] == "english").to_numpy()[lines["song"]]].drop_duplicates("match_key").sample(20_000, random_state=config.SEED).reset_index(drop=True)
    vectors = torch.tensor(embed.load("main", lines["match_key"]).astype(np.float32), device=device())
    sims = torch.triu(vectors @ vectors.T, diagonal=1).cpu().numpy()
    a, b = np.nonzero(sims >= np.quantile(sims[0, 1:], 0.95))
    order = np.argsort(-sims[a, b])
    a, b, total = a[order], b[order], len(lines) * (len(lines) - 1) / 2
    rows = []
    for high, low in zip(RATES, RATES[1:]):
        for i in rng.choice(np.arange(int(low * total), int(high * total)), PER_BAND, replace=False):
            rows.append((lines["text"][a[i]], lines["text"][b[i]], round(float(sims[a[i], b[i]]), 4)))
    return pd.DataFrame(rows, columns=["line_a", "line_b", "similarity"]).sample(frac=1, random_state=config.SEED).reset_index(drop=True)


def draw_songs(rng):
    """Half of the pairs differ clearly in shared lines; in the other half the two measures disagree."""
    scores = pd.read_parquet(config.SCORES_DIR / "songs.parquet").dropna(subset=["commonness_rank"])
    rows, half = [], SONG_PAIRS // 2
    while len(rows) < SONG_PAIRS:
        a, b = scores.iloc[rng.choice(len(scores), 2, replace=False)].itertuples()
        common, stock = b.commonness_rank - a.commonness_rank, b.stock_phrase_score_rank - a.stock_phrase_score_rank
        if (len(rows) < half and abs(common) > 1500) or (len(rows) >= half and common * stock < 0 and min(abs(common), abs(stock)) > 400):
            rows.append((a.song_id, b.song_id, "clear" if len(rows) < half else "measures disagree"))
    return pd.DataFrame(rows, columns=["song_a", "song_b", "kind"]).sample(frac=1, random_state=config.SEED).reset_index(drop=True)


def draw():
    FOLDER.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(config.SEED)
    line_pairs, song_pairs = draw_lines(rng), draw_songs(rng)
    line_pairs.to_csv(FOLDER / "key-lines.csv", index=False)
    song_pairs.to_csv(FOLDER / "key-songs.csv", index=False)
    songs = pd.read_csv(config.SONGS_CSV, keep_default_na=False).set_index("song_id")
    sheet = [f"{i}. A: {p.line_a}\n   B: {p.line_b}" for i, p in line_pairs.iterrows()]
    (FOLDER / "lines.txt").write_text("\n".join(sheet) + "\n")
    parts = []
    for i, pair in song_pairs.iterrows():
        for side in "ab":
            song = songs.loc[pair[f"song_{side}"]]
            lyrics = (config.LYRICS_DIR / song["lyrics_file"]).read_text(encoding="utf-8")
            parts.append(f"=== pair {i}, song {side.upper()}: {song['title']} ({song['credit']}, {song['chart_debut'][:4]})\n{lyrics.strip()}\n")
    (FOLDER / "songs.txt").write_text("\n".join(parts))
    print(f"{len(line_pairs)} line pairs and {len(song_pairs)} song pairs in {FOLDER}")


def merge():
    own = FOLDER / "answers-david.json"
    judges = [json.loads(p.read_text()) for p in ([own] if own.exists() else sorted(FOLDER.glob("answers-*.json")))]
    vote = lambda kind, i: Counter(j[kind][str(i)] for j in judges if str(i) in j[kind]).most_common(1)[0][0]
    votes = lambda kind, i: "".join(j[kind].get(str(i), "-") for j in judges)
    for kind, answer, name in (("lines", "similar", "judged_line_pairs"), ("songs", "more_cliche", "judged_song_pairs")):
        table = pd.read_csv(FOLDER / f"key-{kind}.csv")
        table[answer], table["votes"] = [vote(kind, i) for i in table.index], [votes(kind, i) for i in table.index]
        table["judged_by"] = "David" if own.exists() else "three Claude judges"
        table.to_csv(config.CURATED / f"{name}.csv", index=False)


def agreement():
    """How the scores do against the judged pairs."""
    pairs = pd.read_csv(config.CURATED / "judged_song_pairs.csv")
    scores = pd.read_parquet(config.SCORES_DIR / "songs.parquet").set_index("song_id")
    out = {"pairs": len(pairs)}
    for short, name in (("common", "commonness"), ("stock", "stock_phrase_score")):
        rank = scores[f"{name}_rank"]
        a_first = rank.reindex(pairs["song_a"]).to_numpy() < rank.reindex(pairs["song_b"]).to_numpy()
        out[short] = int((a_first == (pairs["more_cliche"] == "a")).sum())
    pairs = pd.read_csv(config.CURATED / "judged_line_pairs.csv")
    above = pairs["similarity"] >= json.loads((config.WORK / "threshold-main.json").read_text())["threshold"]
    similar = pairs["similar"] == "y"
    return out | {"linePairs": len(pairs), "precision": round(100 * float(similar[above].mean())), "recall": round(100 * float(above[similar].mean()))}


def ask():
    path = FOLDER / "answers-david.json"
    answers = json.loads(path.read_text()) if path.exists() else {"lines": {}, "songs": {}}
    pairs = (FOLDER / "lines.txt").read_text().rstrip("\n").split("\n")
    songs = pd.read_csv(FOLDER / "key-songs.csv")
    names = pd.read_csv(config.SONGS_CSV, keep_default_na=False).set_index("song_id")
    questions = [("lines", str(i), "\n".join(pairs[2 * i : 2 * i + 2]), "Do they say the same thing? (y/n) ", "yn") for i in range(len(pairs) // 2)]
    for i, pair in songs.iterrows():
        shown = "\n".join(f"  {s.upper()}: {names.loc[pair[f'song_{s}'], 'title']} ({names.loc[pair[f'song_{s}'], 'credit']})" for s in "ab")
        questions.append(("songs", str(i), f"{i}. (texts in {FOLDER / 'songs.txt'})\n{shown}", "Which is more cliche? (a/b) ", "ab"))
    for kind, i, text, prompt, allowed in questions:
        while i not in answers[kind]:
            reply = input(f"\n{text}\n{prompt}").strip().lower()
            if reply in tuple(allowed):
                answers[kind][i] = reply
                path.write_text(json.dumps(answers))
    merge()


if __name__ == "__main__":
    {"draw": draw, "merge": merge, "ask": ask}[sys.argv[1]]()
