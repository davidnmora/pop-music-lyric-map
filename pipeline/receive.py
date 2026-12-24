"""Copy songs, lyrics and artists from a sibling clone of the data repo into data/input/ (not committed).

    python -m pipeline.receive

The clone is ../foundational-billboard-hits-data unless FOUNDATIONAL_DATA points elsewhere. Only its files are read; none
of its code is run. Lyrics are copied byte for byte: any fix to a text belongs in the data repo.
"""
import shutil
import sys

import pandas as pd

from pipeline import config

CHART_SONGS = config.DATA_REPO / "charts" / "data" / "songs_top20.csv"
LYRICS_MANIFEST = config.DATA_REPO / "lyrics" / "lyrics" / "songs.csv"
LYRICS_ROOT = config.DATA_REPO / "lyrics"
SONG_ARTISTS = config.DATA_REPO / "artists" / "data" / "build" / "song_artists_top20.csv"
ARTISTS = config.DATA_REPO / "artists" / "data" / "curated" / "artists.csv"
LABELS = config.DATA_REPO / "labels" / "export" / "love_song_labels.csv"  # only for the language of the lyrics


def read(path, columns):
    return pd.read_csv(path, usecols=columns, keep_default_na=False)[columns]


def build_songs():
    """One row per song that has lyrics. `lyrics_file` is relative to data/input/lyrics/."""
    chart = read(CHART_SONGS, ["song_id", "song_display", "performer_display", "chart_debut", "peak_position", "weeks_on_chart"])
    lyrics = read(LYRICS_MANIFEST, ["song_id", "lyrics_path"])
    language = read(LABELS, ["song_id", "lyrics_language"])
    songs = chart.merge(lyrics, on="song_id", validate="one_to_one").merge(language, on="song_id", how="left", validate="one_to_one")
    if len(songs) != len(lyrics):
        sys.exit(f"{len(lyrics) - len(songs)} songs with lyrics are not in {CHART_SONGS.name}")
    songs["lyrics_file"] = songs["lyrics_path"].str.removeprefix("lyrics/")
    return songs.rename(columns={"song_display": "title", "performer_display": "credit", "lyrics_language": "language"}).drop(columns="lyrics_path")


def main():
    missing = [p for p in (CHART_SONGS, LYRICS_MANIFEST, SONG_ARTISTS, ARTISTS, LABELS) if not p.exists()]
    if missing:
        sys.exit("Missing in the data repo (set FOUNDATIONAL_DATA to its path):\n" + "\n".join(f"  {p}" for p in missing))
    songs = build_songs()
    song_artists = read(SONG_ARTISTS, ["song_id", "artist_id", "billed", "position", "role"])
    song_artists = song_artists[song_artists["song_id"].isin(songs["song_id"])]
    artists = read(ARTISTS, ["artist_id", "name"])
    artists = artists[artists["artist_id"].isin(song_artists["artist_id"])]

    shutil.rmtree(config.LYRICS_DIR, ignore_errors=True)
    for name in songs["lyrics_file"]:
        target = config.LYRICS_DIR / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(LYRICS_ROOT / "lyrics" / name, target)
    songs.to_csv(config.SONGS_CSV, index=False)
    song_artists.to_csv(config.SONG_ARTISTS_CSV, index=False)
    artists.to_csv(config.ARTISTS_CSV, index=False)
    print(f"received {len(songs)} songs with lyrics and {len(artists)} artists")


if __name__ == "__main__":
    main()
