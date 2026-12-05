"""Clean Epoch AI's 'Notable AI models' table.

Main steps
1. keep and rename the columns we use
2. convert types (dates, numbers that may arrive as text)
3. handle missing / impossible values
4. split multi-value fields (organisation, country, domain)
5. derive analysis variables (year, log compute, open/closed, region ...)
"""

from pathlib import Path

import numpy as np
import pandas as pd

from src import config
from src.prep_log import PrepLog

DATASET = "epoch"


def load_raw(raw_dir: Path) -> pd.DataFrame:
    path = raw_dir / config.EPOCH_FILE
    if not path.exists():
        raise FileNotFoundError(
            f"Missing {path}. Run `python scripts/fetch_data.py` or download "
            f"{config.EPOCH_URL} into data/raw/epoch/."
        )
    df = pd.read_csv(path, low_memory=False)
    missing = [c for c in config.EPOCH_REQUIRED if c not in df.columns]
    if missing:
        raise KeyError(
            f"Epoch file is missing required columns {missing}. "
            f"Columns found: {list(df.columns)[:40]} ... "
            "Update EPOCH_COLUMNS in src/config.py if Epoch renamed them."
        )
    return df


def _to_number(series: pd.Series) -> pd.Series:
    """Numbers sometimes arrive as text like '1.2e+25' or '3,000,000'."""
    as_text = series.astype("string").str.replace(",", "", regex=False).str.strip()
    return pd.to_numeric(as_text, errors="coerce")


def _first_item(series: pd.Series) -> pd.Series:
    """Multi-select fields are comma-separated; the first item is the lead entry."""
    return series.astype("string").str.split(",").str[0].str.strip()


def _count_items(series: pd.Series) -> pd.Series:
    return series.astype("string").str.split(",").str.len().fillna(0).astype(int)


def _access_group(value) -> str:
    """Collapse Epoch's accessibility categories into four groups.

    Open weights of any licence -> Open; API or hosted product -> Closed.
    A multi-select value that contains open weights counts as Open.
    """
    if pd.isna(value) or str(value).strip() == "":
        return "Unknown"
    text = str(value).lower()
    if "open weights" in text:
        return "Open"
    if "api" in text or "hosted" in text:
        return "Closed"
    if "unreleased" in text:
        return "Unreleased"
    return "Unknown"


def _load_region_map() -> dict:
    table = pd.read_csv(config.COUNTRY_REGION_FILE)
    return dict(zip(table["country"].str.lower(), table["region"]))


def _region(country_field, region_map: dict) -> str:
    if pd.isna(country_field) or str(country_field).strip() == "":
        return "Unknown"
    countries = [c.strip() for c in str(country_field).split(",") if c.strip()]
    regions = {region_map.get(c.lower(), "Other") for c in countries}
    return regions.pop() if len(regions) == 1 else "Multinational"


def clean(raw: pd.DataFrame, log: PrepLog) -> pd.DataFrame:
    n0 = len(raw)
    log.add(DATASET, "load raw CSV", n0, n0, f"{raw.shape[1]} columns in the source file")

    keep = [c for c in config.EPOCH_COLUMNS if c in raw.columns]
    df = raw[keep].rename(columns=config.EPOCH_COLUMNS)
    for optional in config.EPOCH_COLUMNS.values():
        if optional not in df.columns:
            df[optional] = pd.NA
    log.add(DATASET, "select + rename columns", n0, len(df), f"kept {len(keep)} of {raw.shape[1]} columns")

    # --- types
    df["model"] = df["model"].astype("string").str.strip()
    df["publication_date"] = pd.to_datetime(df["publication_date"], errors="coerce")
    for col in ["parameters", "training_compute_flop", "training_cost_usd_2023"]:
        df[col] = _to_number(df[col])
    df["frontier_model"] = (
        df["frontier_model"].astype("string").str.lower().isin(["true", "1", "yes", "checked"])
    )

    # --- remove unusable rows
    before = len(df)
    df = df[df["model"].notna() & (df["model"] != "")]
    log.add(DATASET, "drop rows without a model name", before, len(df))

    before = len(df)
    df = df.drop_duplicates(subset="model", keep="first")
    log.add(DATASET, "drop duplicate model names", before, len(df), "model name is the primary key")

    before = len(df)
    df = df[df["publication_date"].notna()]
    log.add(DATASET, "drop rows with unparseable date", before, len(df), "a model without a date cannot be placed on a timeline")

    # --- impossible values become missing (not dropped: the row is still a real model)
    for col in ["parameters", "training_compute_flop", "training_cost_usd_2023"]:
        bad = (df[col] <= 0).sum()
        df.loc[df[col] <= 0, col] = np.nan
        if bad:
            log.add(DATASET, f"set {col} <= 0 to missing", len(df), len(df), f"{bad} impossible values")

    # --- derived variables
    df["year"] = df["publication_date"].dt.year.astype(int)
    df["decimal_year"] = df["year"] + (df["publication_date"].dt.dayofyear - 1) / 365.25
    df["lead_organization"] = _first_item(df["organization"])
    df["n_organizations"] = _count_items(df["organization"])
    df["primary_domain"] = _first_item(df["domain"]).fillna("Unknown")
    df["is_language_model"] = df["domain"].astype("string").str.contains("Language", na=False)
    df["access_group"] = df["accessibility"].map(_access_group)
    region_map = _load_region_map()
    df["region"] = df["country"].map(lambda c: _region(c, region_map))
    df["log10_compute"] = np.log10(df["training_compute_flop"].astype(float))
    df["log10_parameters"] = np.log10(df["parameters"].astype(float))
    df["compute_disclosed"] = df["training_compute_flop"].notna()

    undisclosed = (~df["compute_disclosed"]).sum()
    log.add(
        DATASET, "derive variables", len(df), len(df),
        f"year, region, open/closed, log compute ... {undisclosed} models have no compute estimate (kept, flagged)",
    )
    return df.sort_values("publication_date").reset_index(drop=True)
