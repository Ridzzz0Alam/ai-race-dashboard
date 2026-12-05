# WORKFLOW — finishing the project in VS Code

**Already done (built and tested on synthetic data):** the full pipeline, the dashboard with all four
questions, linked selection, model search, explorer table, data & sources tab, smoke tests, the
data-preparation notebook, and draft docs.

**Your remaining work:** load the real data, check and fix what real data reveals, write the insights in
your own words, polish, rehearse. Each phase has a checkpoint you verify yourself, and an optional prompt
for the agent (Claude Code reads `CLAUDE.md` + `AGENTS.md` automatically).

---

## Phase 0 — Setup (10 min)

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate     macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q                  # should print "8 passed"
git init && git add -A && git commit -m "starter: pipeline + dashboard"
```
In VS Code: `Ctrl+Shift+P → Python: Select Interpreter → .venv`.

**Checkpoint:** tests pass; `panel serve app/app.py --show` opens the dashboard with the red SAMPLE banner.

---

## Phase 1 — Download the real data (5 min, no agent needed)

```bash
python scripts/fetch_data.py
python -m src.prepare
```
Write the download date into `README.md` (Data sources section).

**Checkpoint:** the prepare log prints, `data/processed/metadata.json` shows `"is_sample": false`,
and the dashboard header is dark (no red banner).

If `prepare` stops with a "missing columns" error, Epoch or Arena renamed a column:
> **Prompt:** `python -m src.prepare` fails with this error: <paste last 15 lines>. Look at the first 5 rows and the column list of the raw file (don't print the whole file) and update only the column mapping in src/config.py.

---

## Phase 2 — Check the real data (the most important phase for your grade)

Open `notebooks/01_data_preparation.ipynb` and **Run All**. Read every output.

1. **Arena category:** the log says which category was kept. If it isn't the overall text leaderboard, set
   `ARENA_PREFERRED_CATEGORY` in `src/config.py` to the right value and re-run.
2. **Regions:** look at the "countries mapped to Other" cell. Add any important missing country to
   `data/reference/country_region.csv`.
3. **Model matching (Q4):** open `data/processed/model_matches.csv`, filter `method = unmatched`.
   Add 10–30 important models by hand to `data/reference/manual_model_matches.csv`
   (e.g. flagship models from OpenAI, Anthropic, Google, Meta, DeepSeek, Alibaba, Mistral).
   Also spot-check every `fuzzy` row: wrong ones get a manual row with an empty `epoch_model`.
4. Re-run `python -m src.prepare` after each change.

> **Prompt:** Read data/processed/model_matches.csv (only the unmatched and fuzzy rows) and the Epoch model list in data/processed/models.parquet. Propose up to 25 manual matches for well-known models as a table for me to check. Do not write them to the file until I confirm each one.

**Checkpoint:** you can say how many rows each step removed and why (the log), and how many models matched.
Commit.

---

## Phase 3 — Look at the dashboard with real data and fix what looks wrong

Click through every tab with filters. Typical real-data issues and prompts:

> **Prompt (crowded chart):** The Q2 bump chart is hard to read with the real data: <describe>. Keep the grey-context + one-highlight design; suggest one change and implement it.

> **Prompt (empty or odd view):** With filters <X>, the <view> shows <problem>. Find the cause in app/app.py and fix it so the view shows a friendly message instead of breaking.

> **Prompt (axis range):** In Q1 the y-axis range starts far below the data when <filter>. Set sensible limits from the filtered data.

**Checkpoint:** no traceback in the terminal while clicking every tab with 3–4 filter combinations;
`python -m pytest -q` passes. Commit.

---

## Phase 4 — Find and write your insights (you, not the agent)

For each question, use the dashboard and write 2–3 sentences in `docs/defense_notes.md` → "Key insights":
the number you found, the view that shows it, and one caveat. Examples of what to look for:
- Q1: doubling time for 2010–now vs. only frontier models (toggle) — does it differ? Compare with Epoch's published ~4–5×/year.
- Q2: which region dominates; when Chinese organisations appear in the leadership chart.
- Q3: the gap at the start vs now; when (if ever) an open model was briefly on top.
- Q4: the correlation r; one model that is far above or below the trend (use hover + highlight).

> **Prompt (optional):** Read docs/defense_notes.md. For each insight I wrote, check the number against data/processed/ with a short pandas query and tell me if anything is wrong. Don't rewrite my text.

---

## Phase 5 — Polish and submit

- Add 3–4 screenshots to `docs/screenshots/` and link them in README.
- Fill the README "Run" and "Data sources" sections with your download date.
- Decide: submit as GitHub repo (`git push`) or ZIP. Real raw data may be large — the `.gitignore` excludes
  `data/raw/` and `data/processed/`; the README explains how to regenerate them. If your teacher wants data
  included, zip the whole folder instead.

> **Prompt:** Review app/app.py for consistent titles (each states its question), axis labels, units and hover fields. List issues first; fix only the ones I approve.

---

## Phase 6 — Rehearse the defense (see docs/defense_notes.md)

Run the 10-minute demo script twice with a timer. Be ready to open `src/clean_epoch.py` and explain one step.

---

## Token-saving habits

- One phase per session (`/clear` or a new chat between phases).
- Run cheap commands yourself (fetch, prepare, serve, pytest); give the agent only the last ~20 lines of errors.
- Never paste data files into chat; ask the agent to read `head()`.
- Commit after every checkpoint, so a bad change is `git checkout .` instead of a long fix conversation.
