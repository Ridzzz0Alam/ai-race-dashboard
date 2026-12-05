# The AI Race. Who Builds the Most Powerful Models, and Does Bigger Mean Better?

An interactive data-visualisation dashboard built with **Panel**, **hvPlot**, **HoloViews**, and **Bokeh** (all part of the [PyViz.org](https://pyviz.org) ecosystem).

Artificial intelligence models have grown in size and capability faster than almost any modern technology, yet information about how big models are and how well they actually perform lives in separate places. This project brings together two public datasets, **Epoch AI's Notable AI Models database** and the full historical **Arena (LMArena) chatbot leaderboard**, into one interactive dashboard so anyone can explore how the AI race has unfolded over time.

> This is strictly a data-visualisation project. No AI model is trained, fine-tuned, or executed. Every chart is built by cleaning, combining, and visualising public records about AI models.

## What You Can Explore

The dashboard is organised around four core analytical questions, supported by global sidebar filters (release years, open or closed access, region, organisation, domain, and frontier models) and a live model search bar.

| Question | What It Investigates | Main Visualisations |
|---|---|---|
| Q1 Scaling | How fast is AI training compute growing over time? | Log-scale scatter plot with a doubling-time trend line, linked via brushing to a parameters-versus-compute scatter plot and a dynamic selection table |
| Q2 Who Leads | Which regions and organisations produce notable models, and who holds the top Arena spot each month? | Region-by-year and organisation-by-year heatmaps alongside a monthly leadership bump chart |
| Q3 Open vs Closed | Are open-weights models catching up with closed proprietary models? | Monthly comparison of the best open and best closed Arena ratings with a shaded performance gap and a gap-over-time view |
| Q4 Compute vs Quality | Does spending more training compute actually produce a higher-rated model? | Log-scale scatter plot comparing training compute against Arena rating, complete with 95% confidence whiskers |

Beyond those four tabs, the dashboard includes two supporting views.

- **Model Explorer** lets you search, sort, and filter the full table of notable models. Clicking any row highlights that model directly inside the Q1 and Q4 charts.
- **Data and Sources** displays the complete step-by-step data-preparation log with row counts before and after every cleaning rule, along with the full model-matching audit table.

## Design Choices

Every chart follows a small set of consistent visual rules so the dashboard stays easy to read.

- **One colour carries one meaning everywhere.** Open-weights models are always blue (`#257de0`), closed models are always orange (`#f47230`), and unreleased or unknown models use neutral greys.
- **Logarithmic scales where values span orders of magnitude.** Training compute and parameter counts grow by more than ten orders of magnitude, so log scales make both early and modern eras legible instead of flattening everything before 2020 to zero.
- **Uncertainty and missingness are shown openly.** Arena ratings include 95% confidence intervals, and undisclosed compute estimates are counted in a top-level metric instead of being guessed.

## Data Sources

All real data was downloaded on **2026-12-05**, covering 1,103 notable Epoch models up to 2026-11-10 and 43 monthly Arena leaderboard snapshots up to 2026-11-22.

| Dataset | Provider | Licence | Local File |
|---|---|---|---|
| Notable AI Models | [Epoch AI](https://epoch.ai/data/ai-models) | CC BY | `data/raw/epoch/notable_ai_models.csv` |
| Leaderboard Dataset (`text`, `full`) | [Arena (LMArena) on Hugging Face](https://huggingface.co/datasets/lmarena-ai/leaderboard-dataset) | CC BY 4.0 | `data/raw/arena/text_full.parquet` |
| Country-to-region lookup | Created for this project | Project asset | `data/reference/country_region.csv` |
| Manual model-name matches | Created for this project | Project asset | `data/reference/manual_model_matches.csv` |

## How the Data Is Prepared

Raw files in `data/raw/` are never modified. The cleaning pipeline reads them, applies documented transformations, and writes clean Parquet and CSV files to `data/processed/`.

1. **Epoch AI cleaning.** The pipeline selects and renames 12 relevant columns, converts dates and scientific-notation numbers stored as text, removes rows missing a name or valid date, drops duplicate model names, converts impossible non-positive values to missing, and splits multi-value fields such as organisation, country, and domain. It then derives release year, geographic region, open-or-closed group, log training compute, and a flag showing whether compute was disclosed. Missing compute values are **kept and flagged rather than imputed**, because closed labs disclose compute far less often than open labs, meaning the missing data is not random.
2. **Arena leaderboard reduction.** Starting from roughly 1.3 million historical leaderboard rows across 29 categories, the pipeline keeps only the `overall` text category, takes the final published snapshot of each month (43 months total), and standardises organisation spelling. It then derives open-or-closed status from each model's licence, and separately computes confidence-interval width, monthly ranks, best open-versus-closed scores, and monthly organisation leadership ranks.
3. **Joining both sources.** Arena and Epoch often name the same model differently (for instance `claude-3-5-sonnet-20241022` in Arena versus `Claude 3.5 Sonnet (October 2024)` in Epoch). Names are first normalised by removing case differences, separators, date stamps, and common serving suffixes. The matcher then applies hand-verified entries from `data/reference/manual_model_matches.csv`, followed by exact matches, and finally a strict fuzzy match that requires version numbers to agree so distinct releases like `gpt-4` and `gpt-4o` are never confused. Unmatched models remain unmatched rather than guessed.
4. **Full transparency.** Every cleaning step records the row count before and after in `data/processed/prep_log.csv` and is visible inside the dashboard. A narrated walkthrough is available in `notebooks/01_data_preparation.ipynb`, and column definitions live in `docs/data_dictionary.md`.

## Project Structure

- `app/app.py` contains the interactive Panel dashboard and reads exclusively from `data/processed/`.
- `src/` holds the modular data pipeline (`config.py`, `clean_epoch.py`, `clean_arena.py`, `match_models.py`, `trends.py`, `prep_log.py`, and `prepare.py`).
- `scripts/` provides `fetch_data.py` to download both real datasets and `make_sample_data.py` to generate synthetic data for automated tests.
- `data/reference/` stores the hand-maintained country-to-region table and manual model-name match rules.
- `notebooks/01_data_preparation.ipynb` walks through the preparation steps with live outputs.
- `tests/test_pipeline.py` runs smoke tests on synthetic data without touching `data/raw/`.

## How to Run

Install the dependencies, download the real datasets, run the preparation pipeline, and launch the dashboard.

```bash
pip install -r requirements.txt
python scripts/fetch_data.py
python -m src.prepare
panel serve app/app.py --show --autoreload
```

If you want to run the test suite without downloading the real datasets, you can generate synthetic test data and run `pytest`. The dashboard displays a clear red banner whenever synthetic data is loaded so it can never be mistaken for real results. After running tests, run `python -m src.prepare` again to restore the real processed data.

```bash
python scripts/make_sample_data.py && python -m src.prepare --sample
python -m pytest -q
```

## Limitations

- Epoch AI training compute figures are often estimates rather than official lab disclosures (indicated by the `Confidence` column).
- Roughly half of notable models, mostly closed commercial releases, do not disclose training compute and therefore cannot be plotted on compute-based charts.
- Arena ratings reflect human crowd preference relative to the other models on the board at that time, so scores can drift as the pool of models changes.
- Only models present in both datasets with a known compute estimate appear in Q4, so the sample size is smaller than the full Epoch catalogue and relies on careful name matching.

## Screenshots

All screenshots below show the live dashboard running on real data downloaded on 2026-12-05.

**Q1 Scaling** shows training compute over time with the doubling-time trend line, linked with parameters versus compute.
![Q1 scaling](docs/screenshots/q1_scaling.jpg)

**Q2 Who Leads** shows notable models by region and by organisation per year (the monthly Arena leadership bump chart sits directly below these heatmaps in the live tab).
![Q2 who leads](docs/screenshots/q2_who_leads.jpg)

**Q3 Open vs Closed** compares the highest-rated open-weights model against the highest-rated closed model each month from December 2023 onward.
![Q3 open vs closed](docs/screenshots/q3_open_vs_closed.jpg)

**Q4 Compute vs Quality** plots training compute against the latest Arena rating with 95% confidence whiskers.
![Q4 compute vs quality](docs/screenshots/q4_compute_vs_quality.jpg)
