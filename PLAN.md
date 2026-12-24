# Plan: pop-music-lyric-map

Every line of every Top 20 Billboard hit since 1958 as a point on a map, placed by meaning. Two things to do with it:

- **Map:** explore it, filtered by time, artist and lyric line.
- **Story:** a guided walk through "What is the most cliche song ever written?"

Replaces `lyric-viz` (2023 prototype). Genre, gender and love-song labels are out.

Status: approved 2026-12-23. What is done is under Progress.

## Can the question be answered?

**Yes for "which songs are the most cliche". No for one single winner.** The story should be honest about that; it is also the better ending.

The 2023 method could not support an answer:

| 2023 notebooks 8 and 9 | Problem | Now |
|---|---|---|
| Neighbours counted in a 10-D UMAP projection | UMAP distorts distance and density | Compare the full embeddings |
| 15 nearest neighbours, so at most 14 per line | "I love you" and a mildly common line tie | Count every line above a similarity threshold |
| Counted lines, own song included | A repeated chorus makes a song its own cliche | Count distinct *other songs* |
| Covers counted | The same song twice looks like a cliche | Leave out covers |
| Some songs had the wrong lyrics | Several top results were artefacts | Lyrics from the data repo |

Two of its ideas are kept: score a song by its lines, and split similar lines into those that came before and after.

### Pilot (2026-12-23, run locally)

8,363 English songs, 242,111 lines (distinct within a song, at least 3 different words), two embedding models. A line's count is the number of other songs with a similar line. A song's score is the mean of log(1 + count) over its lines, for songs with 12 or more lines.

| Test | Result | Meaning |
|---|---|---|
| Same ranking from both models | rank correlation 0.93 | The measure is stable overall |
| Same top 50 from both models | 27 of 50 | Exact places are not stable |
| Score from half a song's lines against the other half | reliability 0.87 | It is a property of the song |
| Resample each song's lines 60 times: who is #1? | 13 or 14 different winners | No single winner |

- **Near the top in both models:** Please Don't Go (KC And The Sunshine Band), Rescue Me (Fontella Bass), Why (Donny Osmond's double A-side, and Frankie Avalon's original), Please Don't Go Girl (New Kids On The Block), You Are (Lionel Richie).
- **Most shared idea:** "I love you" and its variants, in roughly 330 to 370 other songs.
- **Over time:** the average score peaks for songs of the 1980s and 1990s and is lowest in the 2020s, in both models.

**To repeat it:** the threshold is the similarity that only 3 in 100,000 random line pairs reach, set per model because their scales differ: 0.831 for harrier-oss-v1-270m, 0.694 for all-MiniLM-L6-v2 (1 in 10,000 and 1 in 100,000 were also tried; rank correlation across all settings was 0.83 to 0.98). Lines were compared all against all on the Mac's GPU in blocks of 4,096, which takes under a minute per model, so no approximate index is needed. The pilot scripts were throwaway and are not kept.

### What the pilot does not settle

1. **Common is not the same as cliche.** Short plain lines win: the leaders average about 5 words a line, against 7.4 overall. "I love you" is common speech; "I can see it in your eyes" is a stock phrase. The story needs both measures (below).
2. **Repeats within a song.** "I love you" and "I love you so" in one song still count twice. Near-identical lines must be merged.
3. **Double A-sides** ("Why/Lonely Boy") are two songs under one id. Flag them and leave them out of the ranking.
4. **The threshold was set by statistics, not by reading.** It needs checking against pairs judged by a person.

## How cliche is measured

| Term | Definition |
|---|---|
| `line` | A lyric line as the data repo has it, kept once per song. Repeats are found with a `match_key` (ignores case, punctuation and bracketed ad-libs), and near-identical lines are merged for scoring |
| `similar` | Cosine similarity of full embeddings at or above the threshold |
| `other_song_count` | Distinct other songs with a similar line, covers left out |
| `commonness` | Song score: mean of log(1 + `other_song_count`) |
| `stock_phrase_score` | Song score: the same, but each line is compared with what is expected for its length and how ordinary its words are. This rewards formulas over plain speech |
| `earlier_song_rate` | Similar songs per 1,000 *earlier* songs: was it already a cliche when released? Shown only from 1970, when there is enough history |
| `cliche_family` | One exemplar line and all lines similar to it, taken greedily from the most shared line down. Easy to explain, and no chains of loosely related lines |
| `rank_range` | Where the song lands across resamples and both models. The site shows this, never a bare "#1" |

Rules: English songs only for scoring (all languages on the map); at least 12 lines to be ranked; covers are songs with the same title or 30% or more shared lines.

**Checkpoint before writing the story.** You judge about 100 line pairs (similar or not) and 30 song pairs (which is more cliche), without seeing scores. The threshold comes from the first set. If neither score agrees with you on at least 70% of the song pairs, the story becomes "What are pop's biggest cliches?", about cliche families, which the pilot already supports.

## Two rules for the lyrics

1. **The data repo is the only source of truth, and this repo only slices.** It splits texts into lines and counts them; it never repairs them. If a page leftover turns up, the build stops and the fix goes into the data repo. Lines keep their case and spelling: that text is embedded and shown. The `match_key` is only for finding repeats and for search.
2. **No lyrics in git as readable texts.** `data/input/` is pulled in locally and ignored by git. What is committed is the site's packed data: each distinct line once, shuffled across all songs, with line order and repeats dropped. No song can be read in sequence from it.

## Technology

| Part | Choice | Why |
|---|---|---|
| Site | Svelte 5, Vite 8, TypeScript 7, plain Vite app like the network | Current versions; svelte-check 4.8 now accepts TypeScript 7 |
| Drawing | deck.gl 9: `@deck.gl/core`, `layers`, `extensions` (MIT) | Actively developed; documents smooth panning at about 1M points; filters by year on the GPU; has picking |
| Search | A web worker scanning the text in memory | About 250,000 short lines needs no database |
| Embeddings | `microsoft/harrier-oss-v1-270m`, checked against `all-MiniLM-L6-v2`, both local | Multilingual, MIT; no lyrics leave the machine; the pilot embedded all lines with each |
| 2-D layout | UMAP, fixed seed, saved | Positions only; never used for scoring |
| Pipeline | Python 3.12, pinned requirements, Make | Same as the data repo |
| Node | 26, in `.nvmrc` and `.node-version` | Same as the other repos |

**Dropped:** deepscatter (non-commercial licence, last commit May 2025, pins an old Arrow), DuckDB-WASM (a large download for one text search), and tiles (the whole text is 3.3 MB gzipped, so it loads at once).

**Fallback:** if deck.gl misses the speed or size target in phase 3, use regl-scatterplot (MIT). All drawing sits behind one module, so the swap stays local.

## Repo layout

```
pop-music-lyric-map/
  PLAN.md  README.md  Makefile  requirements.txt  .nvmrc  .node-version
  .github/workflows/pages.yml     build web/ and publish
  data/
    input/                        taken from the data repo by `make receive` (never committed: holds the lyrics)
    curated/                      judged pairs, region names, double A-sides (committed)
    work/                         embeddings, caches (not committed)
    build/report.md               counts, stability tests, changes since the last build
  pipeline/
    config.py                     every threshold and path, named and explained
    receive.py                    copy songs, lyrics, artists from the data repo
    lines.py                      split into lines, keep each once per song
    embed.py                      text to vectors, cached by text and model
    similarity.py                 similar lines between songs, covers left out
    cliche.py                     line counts, song scores, families, rank ranges
    layout.py                     2-D positions
    regions.py                    clusters and their names
    export.py                     files for the site
    report.py                     data/build/report.md
    tests/                        small hand-made songs with known answers
  web/
    public/data/                  exported files (committed)
    src/
      App.svelte                  wiring only
      lib/data/                   loading and types
      lib/map/                    drawing, camera, labels, picking
      lib/filters/                year range, artist, lyric search
      lib/panels/                 line and song details, rankings
      lib/story/                  steps, player, card
      lib/url-state.ts            shareable links
```

`App.svelte` in the network is 1,788 lines. Here each area owns its state in its own module.

## Data

**In.** `make receive` reads a sibling clone (or `FOUNDATIONAL_DATA`), as the network does. The data repo does not know this one exists.

| From the data repo | Used for |
|---|---|
| `charts/data/songs_top20.csv` | titles, credits, dates, peaks |
| `lyrics/lyrics/songs.csv` and texts | 8,432 songs with lyrics |
| `artists/data/build/song_artists_top20.csv`, `artists/data/curated/artists.csv` | artist filter; every song with lyrics has artists |
| `lyrics_language` in `labels/export/love_song_labels.csv` | English only for scoring; the one label column used |

**Out**, in `web/public/data/`:

| File | Holds | Loaded |
|---|---|---|
| `points.bin` | per line: position, song, `other_song_count`, region | at start |
| `songs.json`, `artists.json` | details, scores, rank ranges | at start |
| `regions.json`, `families.json` | map labels, cliche families | at start |
| `lines.bin` | the text, compressed, in shuffled order | right after the first draw |
| `similar/{n}.json` | similar lines, in groups of about 100 songs | on click |

Target: first draw within 3 MB, everything at start within 8 MB, gzipped.

## The map

- **Points:** one per line, coloured by `other_song_count`. The same text in several songs is spread into a small cluster instead of stacking.
- **Time:** the network's timeline with a histogram, drag handles and play.
- **Artist:** search and pick one or more; their lines light up, the rest dim.
- **Lyric line:** type words to light matches as you type, or click a line and choose "lines like this one".
- Filters combine, show a match count, and live in the URL.
- **Details:** hover for the line, song, artist and year. Click for the song's lines, most shared first, each with how many songs share it and examples from before and after. Lines are not shown in song order, because the site does not have it.
- **Labels:** region names appear by zoom level. Claude drafts them from sample lines, they are saved in `data/curated/`, and you review them. The 2,420-line hand-placed label file does not carry over, because positions change.
- **Phone and keyboard:** bottom sheet on small screens; search results and song details are real lists, so they work without the canvas.

## The story

Reuses the network's pattern: typed steps that set the era, filter, highlight and camera. Figures come from the export, not typed by hand, so a data refresh cannot leave them wrong.

1. **One line.** "I love you." How many hits say it?
2. **Every line.** Pull back to the whole map; similar lines sit together.
3. **The crowded places.** Visit three or four cliche families, such as "I can see it in your eyes" and "I'll never let you go".
4. **Scoring a line.** Light up every song that shares one line. That count is the score.
5. **Scoring a song.** Take one song's lines, most shared first, as its score builds.
6. **The first answer.** The leaders by commonness, and the catch: they are short, plain songs.
7. **The better question.** Common speech or stock phrase? Re-rank, and watch songs move.
8. **Who said it first?** The same line by year: when does it become a cliche?
9. **The verdict.** A small group, with rank ranges, and why no honest answer names just one.
10. **Your turn.** Look up any song and see its score.

Steps 6 to 9 are written after the checkpoint, from the results.

## Phases

Each phase ends with a commit, a push and an update to Progress below.

| # | Work | Done when |
|---|---|---|
| 0 | **Fix the lyrics at the source.** Remove page leftovers in the data repo and add a check there | Done, see Progress |
| 1 | **Repo and receive.** One GitHub repo, layout above, `make receive`, `lines.py`, and a placeholder page published | Lines built from the input; no lyrics in git; the Pages address opens |
| 2 | **Similarity and scores.** Embeddings, counts, both scores, families, report. Then the checkpoint | Tests pass; stability at least matches the pilot; you have judged the pairs |
| 3 | **Drawing test.** Real points in deck.gl with year filter, dimming and picking | Smooth panning on your Mac, usable on a phone, within the size target; otherwise switch library |
| 4 | **Map.** Layout, regions, filters, details, URL state | All three filters combine; region names reviewed |
| 5 | **Story.** Player, steps, export-driven figures | You have read and approved the text |
| 6 | **Release.** Phone layout, About page with method and limits, README | Live site checked on desktop and phone |
| 7 | **Archive lyric-viz.** Update its README to point here, push, and archive it on GitHub. Update the links in the data repo, network and pop-love-songs READMEs | Repo is read-only; its old site still opens and its README leads here |

Phase 7 comes last, so lyric-viz is archived only once its replacement is live. The local `lyric-viz` folder stays until you say otherwise.

Phases 2 and 3 are independent and can run side by side.

## Risks

| Risk | Response |
|---|---|
| Pages on a private repo needs a paid GitHub plan, which this account does not have | The repo is public. It holds nothing the site does not already serve, and never the lyric texts |
| The lyrics are copyrighted, and not selling them does not settle that | Rule 2 above: no full or ordered texts in the repo or the site. If a rights holder objects, the text can be cut down to short excerpts without losing the map or the scores |
| The scores reward plain speech | Two measures and the checkpoint |
| Refreshing the data moves the whole map | Layout is saved; new songs are placed into it unless a full rebuild is asked for |

## Not included

Genre, gender, love-song types, audio, songs that peaked below #20, and any server.

## Progress

- 2026-12-23: plan and pilot done.
- 2026-12-23: phase 0 done, in the data repo. Leftovers removed from 3,670 texts (852 ads, the rest section tags), with a check that fails if any return. Two songs had another song's lyrics (Cars by Gary Numan, Just A Dream by Jimmy Clanton): both replaced.
- Finding: letter case changes the embeddings (median similarity 0.946 between a line and its lowercase form), so lines are embedded as written. The pilot embedded lowercase lines without punctuation; phase 2 repeats its tests on the text as written.
- 2026-12-23: phase 1: `make receive` and `make lines` give 247,766 lines from 8,430 songs. Two songs have none: Woo-Hoo (no real words) and Sukiyaki by Kyu Sakamoto (Japanese text has no spaces, so the word count fails).
- 2026-12-23: phase 1 done. The site is live at https://davidnmora.github.io/pop-music-lyric-map/ (placeholder).
- Next: phase 2 (embeddings, similarity, scores), up to the checkpoint. Phase 3 (drawing test) can run alongside.
