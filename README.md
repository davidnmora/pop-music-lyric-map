# Pop Music Lyric Map

Every line of every Top 20 Billboard hit since 1958, placed on a map by meaning, and a guided walk through the question
"What is the most cliche song ever written?" [PLAN.md](PLAN.md) has the design, the decisions and what is done.

**Live:** https://davidnmora.github.io/pop-music-lyric-map/ (published by GitHub Actions on every push to `main`)

## Run

Needs Python 3.12 and Node 26.

```
make setup      # once: Python environment and web packages
make dev        # the site, at http://localhost:5173

make receive    # copy songs, lyrics and artists from the data repo into data/input/ (not committed)
make data       # then everything after it: lines, vectors, scores, places, site data, report (about 6 minutes at first)
make judge      # judge the 100 line pairs and 30 song pairs yourself, in place of the AI judges
make test       # pipeline tests
make check      # type-check the site
```

`make receive` reads a sibling clone of the private data repo (`../foundational-billboard-hits-data`, or the path in
`FOUNDATIONAL_DATA`). The site itself runs from committed files and needs neither.

## How it works

| Step | Does |
|---|---|
| `lines.py` | Splits each text into lines, each kept once per song. Leaves out lines of sung sounds and anything over 200 characters |
| `embed.py` | Turns the words of each line into vectors with two models, on this machine. Cached |
| `similarity.py` | Finds every pair of similar lines in different songs, all against all; covers do not count |
| `cliche.py` | Counts the other songs with a similar line, scores and ranks songs with 200 resamples per model, and groups lines into phrases |
| `layout.py`, `regions.py` | Places on the map (saved, so new songs do not move it) and region names (`data/curated/regions.csv`) |
| `export.py`, `story.py` | The site's data, and every figure the story quotes |
| `judge.py`, `report.py` | The blind judgements the scores are held against; [data/build/report.md](data/build/report.md) |

Every threshold is in `pipeline/config.py`. Harrier needs about 8 GB of free memory: do not run two steps at once.

**A new map.** `make layout REBUILD=--rebuild`, then `make regions REBUILD=--rebuild`, which empties the names in
`data/curated/regions.csv` and writes sample lines to `data/work/region_samples.json` to name them from. Then `make export report`.

## Site data

In `web/public/data/`, committed. The `.bin` files are gzipped, because GitHub Pages does not compress them.

| File | Holds |
|---|---|
| `points.bin` | uint32 version, texts, points; then uint16 x, y, song and count per point; uint16 points per text; uint8 region per point |
| `lines.bin` | The distinct lines, one per row, shuffled across all songs. Points follow this order |
| `songs.json` | Columns: title, credit, dates, peak, score, rank and rank range |
| `artists.json`, `regions.json`, `families.json` | Artist and their songs; labels; `[point, songs, lines]` per phrase |
| `similar/{n}.bin` | For songs n × 100 onwards: uint32 count, point ids, offsets, then the similar points, most similar first |
| `story.json`, `meta.json` | Figures for the story and the About page |

All drawing is in `web/src/lib/map/lyric-map.ts`. What the visitor has chosen lives in `web/src/lib/filters/explorer.svelte.ts`.
The story's words are in `web/src/lib/story/steps.ts`. Links hold the state: `from`, `to`, `artist`, `q`, `like`, `song`, `rank`, `story`.

## Lyrics

- The data repo is the only source of truth. This repo slices the texts and never repairs them; a fault is fixed there.
- The texts are never committed here. What is committed is single lines in shuffled order, from which no song can be read in sequence.

## Related repos

| Repo | Role |
|---|---|
| [foundational-billboard-hits-data](https://github.com/davidnmora/foundational-billboard-hits-data) (private) | Builds the charts, lyrics and artists this repo takes in |
| [pop-music-collaboration-network](https://github.com/davidnmora/pop-music-collaboration-network) | Sibling site: who has shared a Billboard hit |
| [lyric-viz](https://github.com/davidnmora/lyric-viz) | Archived. The 2023 prototype this replaces |
