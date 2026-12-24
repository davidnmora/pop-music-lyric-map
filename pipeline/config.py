"""Every path and threshold the pipeline uses."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_REPO = Path(os.environ.get("FOUNDATIONAL_DATA") or ROOT.parent / "foundational-billboard-hits-data").resolve()

INPUT = ROOT / "data" / "input"  # from the data repo; holds the lyrics, never committed
CURATED = ROOT / "data" / "curated"
WORK = ROOT / "data" / "work"
SITE_DATA = ROOT / "web" / "public" / "data"

SONGS_CSV = INPUT / "songs.csv"
SONG_ARTISTS_CSV = INPUT / "song_artists.csv"
ARTISTS_CSV = INPUT / "artists.csv"
LYRICS_DIR = INPUT / "lyrics"

LINES_PARQUET = WORK / "lines.parquet"

# A line needs this many different words to be a point on the map ("Oh yeah, oh yeah" is not one).
MIN_DISTINCT_WORDS = 3
