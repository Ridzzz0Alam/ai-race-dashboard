# The AI Race — who builds the most powerful models, and does bigger mean better?

An interactive data-visualisation dashboard built with **Panel + hvPlot / HoloViews (Bokeh)**, all listed on
[PyViz.org](https://pyviz.org). It combines Epoch AI's database of notable AI models with the full history of
the Arena chatbot leaderboard to answer four questions:

| # | Question | Main views |
|---|---|---|
| Q1 | How fast is AI training compute growing? | log-scale scatter over time with doubling-time trend, linked (brushing) with parameters-vs-compute, selection table |
| Q2 | Who leads — which regions and organisations? | heatmaps region × year and organisation × year; bump chart of monthly Arena leadership |
| Q3 | Are open-weights models catching up with closed ones? | best open vs best closed rating per month with shaded gap; gap over time |
| Q4 | Does more training compute buy a better-rated model? | log-x scatter of compute vs Arena rating with 95% CI whiskers |

Plus a searchable **model explorer** (click a row to highlight the model in Q1 and Q4) and a **Data & sources**
tab with the full data-preparation log and the model-name matching table.

> This is a data-visualisation project: no AI model is trained or run. We clean, combine and visualise data *about* models.

## Data sources

| Dataset | Provider | Licence | File |
|---|---|---|---|
| Notable AI Models | Epoch AI — https://epoch.ai/data/ai-models | CC BY | `data/raw/epoch/notable_ai_models.csv` |
| Leaderboard dataset, subset `text`, split `full` | Arena (LMArena) — https://huggingface.co/datasets/lmarena-ai/leaderboard-dataset | CC BY 4.0 | `data/raw/arena/text_full.parquet` |
| Country → region lookup | made for this project | — | `data/reference/country_region.csv` |
| Manual model-name matches | made for this project | — | `data/reference/manual_model_matches.csv` |

Data downloaded on: **2026-12-05** (Epoch: 1,103 models up to 2026-11-10; Arena: last leaderboard 2026-11-22)

## Data preparation (summary)

1. **Epoch:** select/rename columns · convert dates and numbers stored as text · drop rows without date or name and duplicate names · impossible values (≤ 0) → missing · split multi-value fields (organisation, country, domain) · derive year, region, open/closed group, log compute, "compute disclosed" flag. Missing compute is **kept and flagged, not imputed** (closed labs disclose less, so it is not random).
2. **Arena:** ~1.3 M rows → keep the overall text category → keep the last leaderboard of each month → derive open/closed from licence, confidence-interval width, monthly rank, best open vs best closed per month, organisation ranks.
3. **Join:** Arena and Epoch name models differently (`claude-3-5-sonnet-20240620` vs `Claude 3.5 Sonnet`). Names are normalised (case, separators, date stamps, suffixes like *instruct*), then matched manual → exact → strict fuzzy (version numbers must agree). Unmatched models are reported, never guessed.
4. Every step is logged with row counts in `data/processed/prep_log.csv` and shown in the dashboard.

Details: `notebooks/01_data_preparation.ipynb`, `docs/data_dictionary.md`.

## Run

```bash
pip install -r requirements.txt
python scripts/fetch_data.py        # download both datasets
python -m src.prepare               # build data/processed/
panel serve app/app.py --show
```

Testing without downloading (synthetic data, clearly bannered in the app — never use for results):
```bash
python scripts/make_sample_data.py && python -m src.prepare --sample
python -m pytest -q
```

## Limitations

- Epoch's compute numbers are often estimates (see its *Confidence* column).
- Many models — mostly closed ones — have no compute estimate.
- Arena ratings measure human preference, are relative to the models on the board at the time, and can drift.
- Only models present in both sources appear in Q4; matching is imperfect.

## Screenshots

Real data, downloaded 2026-12-05.

**Q1 · Scaling:** training compute over time with the doubling-time trend, linked with parameters vs compute.
![Q1 scaling](docs/screenshots/q1_scaling.jpg)

**Q2 · Who leads:** notable models by region and by organisation per year.
![Q2 who leads](docs/screenshots/q2_who_leads.jpg)

**Q3 · Open vs closed:** best open-weights vs best closed Arena rating each month, from Dec 2023.
![Q3 open vs closed](docs/screenshots/q3_open_vs_closed.jpg)

**Q4 · Compute vs quality:** training compute vs latest Arena rating, with 95% confidence whiskers.
![Q4 compute vs quality](docs/screenshots/q4_compute_vs_quality.jpg)
