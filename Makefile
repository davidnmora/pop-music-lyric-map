PY := .venv/bin/python

.PHONY: setup receive lines embed scores layout regions export report data judge test dev site check

## Python environment and web packages (Python 3.12, Node 26).
setup:
	/opt/homebrew/opt/python@3.12/bin/python3.12 -m venv .venv && .venv/bin/pip install -q -r requirements.txt
	cd web && npm ci

## Copy songs, lyrics and artists from the data repo's sibling clone into data/input/ (not committed).
receive:
	$(PY) -m pipeline.receive

## Slice the lyrics into lines (data/work/lines.parquet).
lines:
	$(PY) -m pipeline.lines

## Vectors for new lines, with both models (about 6 minutes for all of them; cached).
embed:
	$(PY) -m pipeline.embed

## Similar lines, then line and song scores (under a minute).
scores:
	$(PY) -m pipeline.similarity
	$(PY) -m pipeline.cliche

## Place new lines on the saved map. `make layout REBUILD=--rebuild` draws a new map: then rename the regions too.
layout:
	$(PY) -m pipeline.layout $(REBUILD)

## Check the region names. `make regions REBUILD=--rebuild` divides a new map; fill in data/curated/regions.csv after.
regions:
	$(PY) -m pipeline.regions $(REBUILD)

## The site's data, and the figures the story quotes.
export:
	$(PY) -m pipeline.export
	$(PY) -m pipeline.story

report:
	$(PY) -m pipeline.report

## After `make receive`: everything, on the saved map.
data: lines embed scores layout regions export report

## Judge the line and song pairs yourself, in the terminal; your answers replace the AI judges'.
judge:
	$(PY) -m pipeline.judge ask

test:
	$(PY) -m pytest -q pipeline

## Type-check the site.
check:
	cd web && npm run check

dev:
	cd web && npm run dev

site:
	cd web && npm run build
