# Plan: pop-music-lyric-map

Every line of every Top 20 Billboard hit since 1958 as a point on a map, placed by meaning. Two things to do with it:

- **Map:** explore it, filtered by time, artist and lyric line.
- **Story:** a guided walk through "What is the most cliche song ever written?"

Replaces `lyric-viz` (2023 prototype). Genre, gender and love-song labels are out.

Status: approved 2026-12-23; built and live the same day. Start with [Decisions to review](#decisions-to-review): what was
decided along the way, and how to change it. The sections after it are the plan, updated where the build differs.

## Decisions to review

Most likely to matter first. Each can be changed on its own.

| # | Decision | Why | To change it |
|---|---|---|---|
| 1 | **AI judges stood in for you at the checkpoint.** Three Claude judges rated 100 line pairs and 30 song pairs, blind; the majority counts. The site says so | You asked not to be stopped | `make judge` asks you the same pairs, then `make export report` |
| 2 | **Songs are ranked by shared lines only.** The stock-phrase score is worked out and reported, but not on the site | It agreed with the judges on 18 of 30 song pairs, under the 70% bar; shared lines agreed on 22 | `stock_phrase_score` is in `data/work/scores/songs.parquet`; add it to `song_columns` in `export.py` and to the Rankings panel |
| 3 | **The story's text** is written and live, not yet approved by you | Phase 5 asked for your approval | `web/src/lib/story/steps.ts` holds the words; numbers fill in themselves |
| 4 | **Region names** (152) were drafted by Claude and only skimmed. The vaguest areas: "Come along with me", "Hands up and move", "Lips and friends", "Mirrors and magazines" | Phase 4 asked for your review | Edit `name` in `data/curated/regions.csv`, then `make export` |
| 5 | **Only the words of a line are compared**, without case, punctuation or bracketed ad-libs. This reverses the earlier finding that lines should be embedded as written | It told similar from different better on the judged pairs (AUC 0.84 against 0.80), and the same words now always match | `match_key` in `embed.py` and `similarity.py` |
| 6 | **Lines of sung sounds or numbers are left out** ("Ooh, oh, yeah", "One, two, three, four"), as is anything over 200 characters | They came out as pop's top cliche; long passages could hold most of a text | `SOUNDS`, `NUMBERS`, `MAX_LINE_CHARS` in `config.py` |
| 7 | **Similar means 3 in 100,000 random pairs**, as in the pilot. 77% of judged pairs above it are similar, and 81% of the similar ones are above it | Rates from 2 to 6 in 100,000 did about equally well | `RANDOM_PAIR_RATE` in `config.py` |
| 8 | **27 records with a slash in the title are kept as one song** (medleys, mashups, "24/7"); the other 63 are double A-sides and not ranked | One recording, one song | `data/curated/double_a_sides.csv` |
| 9 | **"Was it already a cliche?" is shown as a count** ("9 of its 20 lines had already been sung"), not as a rate per 1,000 earlier songs | The rate came out at fractions nobody could picture | `said_earlier` in `cliche.py` |
| 10 | **One search box** for lyrics, artists and songs, and the lyric text itself appears when you zoom in | Fewer controls | `Search.svelte`, `Labels.svelte` |

**Open questions in the lyrics** (data repo, nothing changed): 2Pac's "Thugz Mansion" may be a remix text, and "Somebody To
Love" (Justin Bieber feat. Usher) may be the version without Usher.

**Below the pilot:** half a song predicts its other half at 0.84 (pilot 0.87) and both models share 25 of their top 50
(pilot 27). Their overall agreement is the same, 0.93. The pilot also counted ad-libs and near-repeats, which may explain it.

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
| `line` | A lyric line as the data repo has it, kept once per song. Repeats are found with a `match_key` (ignores case, punctuation and bracketed ad-libs), and near-identical lines are merged for scoring. Lines of sung sounds or numbers are left out |
| `similar` | Cosine similarity of full embeddings at or above the threshold (0.910 for harrier, 0.695 for MiniLM) |
| `other_song_count` | Distinct other songs with a similar line, covers left out |
| `commonness` | Song score: mean of log(1 + `other_song_count`) |
| `stock_phrase_score` | Song score: the same, but each line is compared with what is expected for its length and how ordinary its words are. This rewards formulas over plain speech. It failed the checkpoint, so it is only in the report |
| `earlier_lines` | How many of a song's lines an earlier hit already had. Shown only from 1970, when there is enough history |
| `cliche_family` | One exemplar line and all lines similar to it, taken greedily from the most shared line down, and named by its most usual wording (used word for word by 3 or more songs). Easy to explain, and no chains of loosely related lines |
| `rank_range` | Where the song lands across resamples and both models. The site shows this, never a bare "#1" |

Rules: English songs only for scoring (all languages on the map); at least 12 lines to be ranked; covers are songs with the same title or 30% or more shared lines, and several versions of one song count as one.

**Checkpoint before writing the story.** You judge about 100 line pairs (similar or not) and 30 song pairs (which is more cliche), without seeing scores. The threshold comes from the first set. If neither score agrees with you on at least 70% of the song pairs, the story becomes "What are pop's biggest cliches?", about cliche families, which the pilot already supports.

## Two rules for the lyrics

1. **The data repo is the only source of truth, and this repo only slices.** It splits texts into lines and counts them; it never repairs them. If a page leftover turns up, the build stops and the fix goes into the data repo. Lines keep their case and spelling where they are shown. The `match_key`, their bare words, finds repeats and is what gets embedded.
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
    story.py                      the figures the story quotes
    judge.py                      the blind judgements, and `make judge`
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
| `lines.bin` | the text, compressed, in shuffled order | with the rest, drawn without waiting for it |
| `similar/{n}.bin` | similar lines, in groups of about 100 songs | on click |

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
- 2026-12-23: more page leftovers (blurbs, credits, stage notes) turned up in 447 texts and were removed in the data repo; its check now covers them.
- 2026-12-23: phase 2 done: 246,286 lines from 8,430 songs, 7,963 ranked. "I love you" and its variants are in 448 songs. Figures in [data/build/report.md](data/build/report.md).
- 2026-12-23: phase 3 done: deck.gl holds 60 frames a second for panning, zooming and playing on an M2 Max. First draw needs about 2.4 MB, everything at start about 6.1 MB. The phone layout was checked in an emulated phone, not on a real one.
- 2026-12-23: phases 4, 5 and 6 done, apart from your review of the region names and the story (decisions 3 and 4).
- 2026-12-23: phase 7 done: lyric-viz points here and is archived on GitHub; the other repos' READMEs link here. The local `lyric-viz` folder stays.
