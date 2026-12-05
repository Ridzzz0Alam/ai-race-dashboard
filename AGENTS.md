# AGENTS.md — project brief for AI coding agents

Read this first in every session. It applies to any agent (Claude Code, GitHub Copilot agent mode,
Cursor, Codex). `CLAUDE.md` imports this file and adds Claude-specific notes.

## Project

University data-visualisation project: **"The AI Race — who builds the most powerful models, and does bigger mean better?"**
An interactive dashboard over two public datasets about AI models. **This is a data-visualisation project, not a
machine-learning project:** we never train, fine-tune or run AI models; we clean, combine and visualise data about them.

The student must defend every step orally. Prefer simple, readable, commented code over clever code.
Comments explain *why*. Never add a feature the student cannot explain in two sentences.

## Stack

- Python 3.11+, pandas, numpy
- **Panel 1.10+** (`pn.template.FastListTemplate`, `pn.bind`, `pn.widgets.Tabulator`) — use `label=` (not `name=`) for widgets
- **hvPlot / HoloViews** with the Bokeh backend (`link_selections` for linked brushing)
- All of these are listed on PyViz.org (an assessment requirement)

## Commands

```bash
pip install -r requirements.txt
python scripts/fetch_data.py          # download real data  -> data/raw/
python -m src.prepare                 # clean + join        -> data/processed/
panel serve app/app.py --show --autoreload
python -m pytest -q                   # smoke tests (synthetic sample, never touches data/raw)
python scripts/make_sample_data.py && python -m src.prepare --sample   # synthetic test data
```

## Layout

```
scripts/fetch_data.py       download Epoch CSV + Arena parquet (Hugging Face `datasets`)
scripts/make_sample_data.py SYNTHETIC test data with the real schemas (testing only)
src/config.py               paths, URLs, column names, colours, settings - change things here
src/clean_epoch.py          Epoch cleaning + derived variables
src/clean_arena.py          Arena monthly reduction, open-vs-closed, organisation ranks
src/match_models.py         Arena <-> Epoch model-name matching (manual > exact > strict fuzzy)
src/trends.py               log-linear doubling-time summary (descriptive, not predictive)
src/prepare.py              pipeline: raw -> data/processed/*.parquet + prep_log.csv + metadata.json
src/prep_log.py             records every cleaning step with row counts
data/reference/             hand-made lookup tables (country -> region, manual name matches)
app/app.py                  the dashboard; reads ONLY data/processed/
notebooks/01_data_preparation.ipynb   narrated walk-through of the pipeline for the defense
docs/                       defense notes, data dictionary
tests/test_pipeline.py      smoke tests
```

## Analytical questions (every view must serve one)

- **Q1 Scaling:** how fast is training compute growing? (log scatter + doubling-time trend, linked with parameters-vs-compute)
- **Q2 Who leads:** which regions / organisations produce notable models, and who held the best Arena model each month? (heatmaps + bump chart)
- **Q3 Open vs closed:** is the gap between the best open-weights and best closed model shrinking? (two lines + shaded gap)
- **Q4 Compute vs quality:** does more training compute buy a higher Arena rating? (log-x scatter with confidence whiskers)

## Data rules (non-negotiable)

1. **Never invent, hand-type or "fill in" data.** If a file is missing, stop and tell the student what to download.
2. `data/raw/` is read-only. All outputs go to `data/processed/`.
3. **Never present synthetic sample data as results.** It exists only for tests; the app shows a red banner when it is loaded.
4. Every cleaning decision is logged through `PrepLog` with rows before/after and a one-line reason.
5. Missing compute values are **kept and flagged, not imputed** (missing-not-at-random: closed labs disclose less).
6. Model-name matching: add fixes to `data/reference/manual_model_matches.csv`; never loosen the fuzzy rule so that
   different version numbers can match (`gpt-4` must never match `gpt-4o`, `3.1-70b` never `3.1-405b`).
7. Cite both sources (Epoch AI, CC BY; Arena, CC BY 4.0) in README and in the app's Data & sources tab.

## Design rules

- Colour carries one meaning everywhere: **Open = #257de0 (blue), Closed = #f47230 (orange)**, unreleased/unknown = greys.
  Do not add new categorical colours; use grey for context and one accent for the highlighted entity.
- Every chart: a title that states its question, axis labels with units/scale, hover tooltips.
- No dual y-axes. No pie charts. Log scales where values span orders of magnitude (and say "log scale" in the label).
- Sidebar filters apply to every Epoch-based view; Arena-only views (Q3, bump chart) say so.
- Keep the app stable: every view handles an empty filter result with a friendly message instead of an error.

## Working style

- Small steps. After each change: run `python -m pytest -q`, then `panel serve` and click through. Summarise in 3–5 lines.
- Edit, don't rewrite whole files. Ask before adding dependencies.
- When reading data, look at `head()` / a few rows — never print whole files into the chat.
