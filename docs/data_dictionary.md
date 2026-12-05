# Data dictionary — data/processed/

## models.parquet (Epoch, one row per model)

| column | type | meaning / derivation |
|---|---|---|
| model | text | model name (unique key) |
| organization | text | all developing organisations, comma-separated (raw) |
| lead_organization | text | **derived**: first organisation listed |
| n_organizations | int | **derived**: number of organisations |
| publication_date | date | release / publication date |
| year, decimal_year | int, float | **derived** from publication_date |
| domain / primary_domain | text | all domains (raw) / **derived** first domain |
| is_language_model | bool | **derived**: domain contains "Language" |
| country | text | country/countries of the organisation (raw) |
| region | text | **derived** via `data/reference/country_region.csv`: United States, China, Europe, Other, Multinational, Unknown |
| org_type | text | industry / academia / … (raw) |
| parameters | float | learnable parameters; ≤ 0 set to missing |
| training_compute_flop | float | total training compute in FLOP; ≤ 0 set to missing |
| training_cost_usd_2023 | float | estimated compute cost, 2023 USD |
| accessibility | text | Epoch's accessibility categories (raw) |
| access_group | text | **derived**: Open (any open weights) / Closed (API or hosted) / Unreleased / Unknown |
| frontier_model | bool | top 5 by compute at release |
| confidence | text | Epoch's confidence in the estimates |
| log10_compute, log10_parameters | float | **derived** |
| compute_disclosed | bool | **derived**: compute estimate exists |

## arena_monthly.parquet (Arena, one row per model per month)

month · leaderboard_publish_date · model_name · organization · license · **access_group** (Proprietary → Closed, any other licence → Open) · rating · rating_lower · rating_upper · **ci_width** · vote_count · **rank_in_month**

## open_vs_closed.parquet (one row per month)

best_open_rating/model/org · best_closed_rating/model/org · **gap** = best closed − best open

## org_rank.parquet

Each organisation's best model per month and its rank among organisations (only organisations that were ever in the top 8).

## region_year.parquet

models (count), median_log10_compute, open_share per region × year.

## joined.parquet (Arena ∩ Epoch)

Latest Arena rating per model + Epoch compute/parameters/region; `method` (manual/exact/fuzzy) and `score` of the name match.

## model_matches.csv · prep_log.csv · metadata.json

Every Arena name with its match result · every cleaning step with row counts · sources, date ranges, `is_sample` flag.
