# Pop Music Lyric Map

Every line of every Top 20 Billboard hit since 1958, placed on a map by meaning, and a guided walk through the question
"What is the most cliche song ever written?" In progress: [PLAN.md](PLAN.md) has the design, the phases and what is done.

**Live:** https://davidnmora.github.io/pop-music-lyric-map/ (published by GitHub Actions on every push to `main`)

## Run

Needs Python 3.12 and Node 26.

```
make setup      # once: Python environment and web packages
make dev        # the site, at http://localhost:5173

make receive    # copy songs, lyrics and artists from the data repo into data/input/ (not committed)
make lines      # slice the lyrics into lines
make test       # pipeline tests
make check      # type-check the site
```

`make receive` reads a sibling clone of the private data repo (`../foundational-billboard-hits-data`, or the path in
`FOUNDATIONAL_DATA`). The site itself runs from committed files and needs neither.

## Lyrics

- The data repo is the only source of truth. This repo slices the texts and never repairs them; a fault is fixed there.
- The texts are never committed here.

## Related repos

| Repo | Role |
|---|---|
| [foundational-billboard-hits-data](https://github.com/davidnmora/foundational-billboard-hits-data) (private) | Builds the charts, lyrics and artists this repo takes in |
| [pop-music-collaboration-network](https://github.com/davidnmora/pop-music-collaboration-network) | Sibling site: who has shared a Billboard hit |
| [lyric-viz](https://github.com/davidnmora/lyric-viz) | The 2023 prototype this replaces |
