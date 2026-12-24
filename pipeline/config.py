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
# Two of them must be more than a sung sound or a number: "Ooh, oh, yeah" and "One, two, three, four" are left out.
SOUNDS = set("""
    a ah aah ahh ay aye ayy bop boom da dee di do doh doo dum eh em er ey ha haa hah hee heh hey hmm hm ho hoo hoh huh la lala
    lo mm mmm mhm na nah nana naw o oh ohh oo ooh oooh ooo ohoh ow oww oy sha shoo skrrt uh uhh uhuh uh-huh um umm wah wee
    whoa whoah whoo woah wo woh woo wooh ya yah yay yea yeah yeahh yeh yep yo yow yup
""".split())
NUMBERS = set("one two three four five six seven eight nine ten 1 2 3 4 5 6 7 8 9 10".split())
# Longer than this is a spoken passage or prose, not a line, and could hold most of a text.
MAX_LINE_CHARS = 200

# --- Similarity ---
# `main` places the lines and lists similar ones; `check` repeats every score, so that no result rests on one model.
MODELS = {
    "main": "microsoft/harrier-oss-v1-270m",
    "check": "sentence-transformers/all-MiniLM-L6-v2",
}
# The instruction a model was trained to be given for this task.
PROMPTS = {"main": "sts_query", "check": None}
EMBED_MAX_TOKENS = 128
# Two lines are `similar` when their cosine similarity is one that only this share of random line pairs reaches. The
# similarity itself is worked out per model, because their scales differ (see data/build/report.md). The rate comes from
# the judged line pairs (data/curated/judged_line_pairs.csv): rates from 2 to 6 in
# 100,000 agree with them about equally well, and about 4 in 5 pairs above this one were judged similar.
RANDOM_PAIR_RATE = 3e-5
RANDOM_PAIR_SAMPLE = 24_000  # lines compared all against all to find that similarity
BLOCK = 1024  # lines compared at a time on the GPU: about 1 GB

# Songs that share this part of the shorter song's lines are versions of one song (covers).
COVER_SHARED_LINES = 0.30
COVER_MIN_LINES = 4

# --- Scores ---
MIN_LINES_TO_RANK = 12  # lines as written
MIN_IDEAS_TO_RANK = 8  # after near-identical lines are merged
RESAMPLES = 200
RANK_RANGE = (5, 95)  # percentiles of a song's rank over the resamples of both models
EARLIER_FROM_YEAR = 1970  # before this there is too little history to call anything a cliche already
ORDINARINESS_BINS = 10
FAMILIES = 400
FAMILY_MIN_SONGS = 3  # a phrase can stand for a family when this many songs have it word for word

# --- Map ---
SEED = 7
UMAP_NEIGHBORS = 15
UMAP_MIN_DIST = 0.0
UMAP_EPOCHS = 250
REGION_COUNTS = {1: 22, 2: 130}  # level: how many

SCORES_DIR = WORK / "scores"
LAYOUT_PARQUET = WORK / "layout.parquet"
REGIONS_CSV = CURATED / "regions.csv"
DOUBLE_SIDES_CSV = CURATED / "double_a_sides.csv"
BUILD = ROOT / "data" / "build"
SIMILAR_SONGS_PER_FILE = 100
