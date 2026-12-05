"""Full data-preparation pipeline: raw files -> data/processed/*.parquet

Run from the project root:
    python -m src.prepare                 # real data in data/raw/
    python -m src.prepare --sample        # synthetic test data in data/sample_raw/

Outputs
    models.parquet          cleaned Epoch models (one row per model)
    arena_monthly.parquet   one Arena snapshot per month (model x month)
    open_vs_closed.parquet  best open vs best closed rating per month
    org_rank.parquet        organisation leadership ranks per month (bump chart)
    region_year.parquet     model counts and median compute by region x year
    joined.parquet          Arena models matched to Epoch (compute vs rating)
    model_matches.csv       every Arena name and how (or whether) it matched
    prep_log.csv            every cleaning step with row counts
    metadata.json           sources, dates covered, sample flag
"""

import argparse
import json
from datetime import date

import numpy as np
import pandas as pd

from src import clean_arena, clean_epoch, config, match_models
from src.prep_log import PrepLog


def region_year(models: pd.DataFrame) -> pd.DataFrame:
    return (
        models.groupby(["region", "year"])
        .agg(models=("model", "size"),
             median_log10_compute=("log10_compute", "median"),
             open_share=("access_group", lambda s: (s == "Open").mean()))
        .reset_index()
    )


def build_joined(models: pd.DataFrame, arena_monthly: pd.DataFrame, log: PrepLog):
    latest = clean_arena.latest_rating_per_model(arena_monthly)
    matches = match_models.match(latest["model_name"], models["model"])
    joined = (
        latest.merge(matches[["arena_model_name", "epoch_model", "method", "score"]],
                     left_on="model_name", right_on="arena_model_name", how="left")
        .dropna(subset=["epoch_model"])
        .merge(models[["model", "publication_date", "training_compute_flop", "log10_compute",
                       "parameters", "region", "lead_organization", "access_group"]]
               .rename(columns={"access_group": "epoch_access_group"}),
               left_on="epoch_model", right_on="model", how="inner")
    )
    # several Arena variants can map to one Epoch model: keep the best-rated variant
    before = len(joined)
    joined = joined.sort_values("rating", ascending=False).drop_duplicates("epoch_model")
    counts = matches["method"].value_counts().to_dict()
    log.add("join", "match Arena names to Epoch", len(latest), len(joined),
            f"methods: {counts}; {before - len(joined)} duplicate variants collapsed")
    return joined.drop(columns=["arena_model_name", "model"]), matches


def main(sample: bool = False) -> None:
    raw_dir = config.SAMPLE_RAW_DIR if sample else config.RAW_DIR
    is_sample = (raw_dir / config.SAMPLE_MARKER).exists()
    out = config.PROCESSED_DIR
    out.mkdir(parents=True, exist_ok=True)
    log = PrepLog()

    print(f"Reading raw data from {raw_dir.relative_to(config.ROOT)}"
          + ("  [SYNTHETIC SAMPLE]" if is_sample else ""))

    models = clean_epoch.clean(clean_epoch.load_raw(raw_dir), log)
    arena_monthly = clean_arena.clean(clean_arena.load_raw(raw_dir), log)
    # Comparisons between labs need the main closed models on the board; early months
    # lack them. Q4 still uses every month (it only needs each model's latest rating).
    start = pd.Timestamp(config.ARENA_COMPARISON_START)
    arena_compare = arena_monthly[arena_monthly["month"] >= start]
    log.add("arena", f"comparisons (Q3, leadership) start {start:%b %Y}", len(arena_monthly), len(arena_compare),
            "earlier leaderboards contain no GPT-4 or Claude; PaLM-2 is the only closed model")
    ovc = clean_arena.open_vs_closed(arena_compare)
    org_rank = clean_arena.org_monthly_rank(arena_compare)
    ry = region_year(models)
    joined, matches = build_joined(models, arena_monthly, log)

    models.to_parquet(out / "models.parquet", index=False)
    arena_monthly.to_parquet(out / "arena_monthly.parquet", index=False)
    ovc.to_parquet(out / "open_vs_closed.parquet", index=False)
    org_rank.to_parquet(out / "org_rank.parquet", index=False)
    ry.to_parquet(out / "region_year.parquet", index=False)
    joined.to_parquet(out / "joined.parquet", index=False)
    matches.to_csv(out / "model_matches.csv", index=False)
    log.to_frame().to_csv(out / "prep_log.csv", index=False)

    meta = {
        "is_sample": is_sample,
        "prepared_on": date.today().isoformat(),
        "epoch_source": config.EPOCH_URL,
        "arena_source": config.ARENA_PAGE,
        "epoch_models": int(len(models)),
        "epoch_date_range": [str(models["publication_date"].min().date()),
                             str(models["publication_date"].max().date())],
        "arena_months": int(arena_monthly["month"].nunique()),
        "arena_last_leaderboard": str(arena_monthly["leaderboard_publish_date"].max().date()),
        "matched_models": int(len(joined)),
        "compute_undisclosed_share": float(np.round(1 - models["compute_disclosed"].mean(), 3)),
    }
    (out / "metadata.json").write_text(json.dumps(meta, indent=2))

    print("\nPreparation log:")
    log.print()
    print(f"\nWrote {len(list(out.glob('*')))} files to {out.relative_to(config.ROOT)}/")
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--sample", action="store_true", help="use synthetic data in data/sample_raw/")
    main(sample=parser.parse_args().sample)
