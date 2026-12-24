PY := .venv/bin/python

.PHONY: setup receive lines test dev site check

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

test:
	$(PY) -m pytest -q pipeline

## Type-check the site.
check:
	cd web && npm run check

dev:
	cd web && npm run dev

site:
	cd web && npm run build
