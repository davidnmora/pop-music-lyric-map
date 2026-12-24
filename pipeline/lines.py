"""Slice each lyric text into lines, each kept once per song. Text is never changed, only split.

    python -m pipeline.lines

`text` is the line as the data repo has it, and what the site shows. `match_key` is its words without case, punctuation and
bracketed ad-libs: it finds repeats and is what gets embedded.
"""
import re
import sys

import pandas as pd

from pipeline import config

BRACKETED = re.compile(r"\([^)]*\)")
NOT_WORD = re.compile(r"[^\w' ]+")
# The data repo removes these. Finding one means its check was skipped: stop, and fix it there.
PAGE_LEFTOVER = re.compile(r"Get tickets as low as|\[(?:chorus|verse|bridge|intro|outro)\b", re.IGNORECASE)


def _plain(text):
    return " ".join(NOT_WORD.sub(" ", text.casefold().replace("’", "'")).split())


def match_key(text):
    """The words of a line without case, punctuation or bracketed ad-libs (kept when the whole line is bracketed)."""
    return _plain(BRACKETED.sub(" ", text)) or _plain(text)


def is_line(key):
    """Enough different words to say something. "a" and "do" are words as well as sounds, so they count when others do."""
    words = set(key.split())
    return len(words) >= config.MIN_DISTINCT_WORDS and len(words - config.SOUNDS - config.NUMBERS) >= 2


def slice_song(lyrics):
    """The distinct lines of one text, in order, as (text, match_key), leaving out lines with too few words and passages of prose."""
    kept = {}
    for text in lyrics.split("\n"):
        text = text.strip()
        key = match_key(text)
        if is_line(key) and len(text) <= config.MAX_LINE_CHARS:
            kept.setdefault(key, text)
    return [(text, key) for key, text in kept.items()]


def main():
    songs = pd.read_csv(config.SONGS_CSV, keep_default_na=False)
    rows, leftovers = [], []
    for song in songs.itertuples():
        lyrics = (config.LYRICS_DIR / song.lyrics_file).read_text(encoding="utf-8")
        if PAGE_LEFTOVER.search(lyrics):
            leftovers.append(song.song_id)
        rows += [(song.song_id, text, key) for text, key in slice_song(lyrics)]
    if leftovers:
        sys.exit(f"{len(leftovers)} texts hold page leftovers; fix them in the data repo: {leftovers[:5]}")
    lines = pd.DataFrame(rows, columns=["song_id", "text", "match_key"])
    config.WORK.mkdir(parents=True, exist_ok=True)
    lines.to_parquet(config.LINES_PARQUET, index=False)
    print(f"{len(lines)} lines from {lines['song_id'].nunique()} of {len(songs)} songs")


if __name__ == "__main__":
    main()
