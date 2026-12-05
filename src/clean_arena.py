"""Clean the Arena (LMArena) text-leaderboard history.

The raw 'full' split holds every leaderboard ever published: over a million
rows. We reduce it to one snapshot per month for one category, which is all
the questions need, then derive open/closed and monthly leaders.
"""

from pathlib import Path

import pandas as pd

from src import config
from src.prep_log import PrepLog

DATASET = "arena"


def load_raw(raw_dir: Path) -> pd.DataFrame:
    path = raw_dir / config.ARENA_FILE
    if not path.exists():
        raise FileNotFoundError(
            f"Missing {path}. Run `python scripts/fetch_data.py` (needs the `datasets` package)."
        )
    df = pd.read_parquet(path)
    missing = [c for c in config.ARENA_REQUIRED if c not in df.columns]
    if missing:
        raise KeyError(f"Arena file is missing columns {missing}. Columns found: {list(df.columns)}")
    return df


def _license_group(value) -> str:
    if pd.isna(value) or str(value).strip() == "":
        return "Unknown"
    return "Closed" if "proprietary" in str(value).lower() else "Open"


def choose_category(df: pd.DataFrame) -> str:
    """Prefer the 'overall' leaderboard; otherwise the category published most often."""
    cats = df["category"].astype("string").str.lower()
    if (cats == config.ARENA_PREFERRED_CATEGORY).any():
        return df.loc[cats == config.ARENA_PREFERRED_CATEGORY, "category"].iloc[0]
    return df.groupby("category")["leaderboard_publish_date"].nunique().idxmax()


def clean(raw: pd.DataFrame, log: PrepLog) -> pd.DataFrame:
    n0 = len(raw)
    log.add(DATASET, "load raw leaderboard history", n0, n0, f"{raw['category'].nunique()} categories")

    category = choose_category(raw)
    df = raw[raw["category"] == category].copy()
    log.add(DATASET, f"keep category '{category}'", n0, len(df), "one comparable leaderboard")

    df["leaderboard_publish_date"] = pd.to_datetime(df["leaderboard_publish_date"], errors="coerce")
    for col in ["rating", "rating_lower", "rating_upper", "vote_count"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    before = len(df)
    df = df.dropna(subset=["model_name", "rating", "leaderboard_publish_date"])
    log.add(DATASET, "drop rows missing name, rating or date", before, len(df))

    # one snapshot per month: the last leaderboard published that month
    df["month"] = df["leaderboard_publish_date"].dt.to_period("M").dt.to_timestamp()
    last = df.groupby("month")["leaderboard_publish_date"].transform("max")
    before = len(df)
    df = df[df["leaderboard_publish_date"] == last]
    log.add(DATASET, "keep last snapshot of each month", before, len(df),
            f"{df['month'].nunique()} monthly snapshots")

    before = len(df)
    df = df.sort_values("vote_count", ascending=False).drop_duplicates(["month", "model_name"])
    log.add(DATASET, "drop duplicate model rows per month", before, len(df))

    df["access_group"] = df["license"].map(_license_group)
    # Arena spells some organisations two ways over time ('Bytedance' / 'bytedance'),
    # which would split one organisation into two lines; lower-case unifies them.
    # Some recent rows have an empty organisation: treat those as unknown.
    org = df["organization"].astype("string").str.strip()
    n_before = org.nunique()
    org = org.str.lower()
    df["organization"] = org.replace("", pd.NA).fillna("unknown")
    log.add(DATASET, "unify organisation spelling (lower-case)", len(df), len(df),
            f"{n_before} -> {df['organization'].nunique()} organisation names; empty names -> 'unknown'")
    df["ci_width"] = df["rating_upper"] - df["rating_lower"]
    df["rank_in_month"] = df.groupby("month")["rating"].rank(ascending=False, method="min").astype(int)
    log.add(DATASET, "derive open/closed, CI width, monthly rank", len(df), len(df))

    keep = ["month", "leaderboard_publish_date", "model_name", "organization", "license",
            "access_group", "rating", "rating_lower", "rating_upper", "ci_width",
            "vote_count", "rank_in_month"]
    return df[keep].sort_values(["month", "rank_in_month"]).reset_index(drop=True)


def open_vs_closed(monthly: pd.DataFrame) -> pd.DataFrame:
    """Best open and best closed model per month, and the gap between them."""
    rows = []
    for month, g in monthly.groupby("month"):
        row = {"month": month}
        for group in ["Open", "Closed"]:
            sub = g[g["access_group"] == group]
            if len(sub):
                best = sub.loc[sub["rating"].idxmax()]
                row[f"best_{group.lower()}_rating"] = best["rating"]
                row[f"best_{group.lower()}_model"] = best["model_name"]
                row[f"best_{group.lower()}_org"] = best["organization"]
        rows.append(row)
    out = pd.DataFrame(rows)
    out["gap"] = out["best_closed_rating"] - out["best_open_rating"]
    return out


def org_monthly_rank(monthly: pd.DataFrame, top_n: int = config.TOP_N_ORGS_BUMP) -> pd.DataFrame:
    """Each organisation's best model per month, ranked among organisations.

    Only organisations that were ever in the top `top_n` are kept, so the bump
    chart stays readable.
    """
    best = (
        monthly.sort_values("rating", ascending=False)
        .drop_duplicates(["month", "organization"])
        [["month", "organization", "model_name", "rating", "access_group"]]
    )
    best["org_rank"] = best.groupby("month")["rating"].rank(ascending=False, method="min").astype(int)
    ever_top = best.loc[best["org_rank"] <= top_n, "organization"].unique()
    return best[best["organization"].isin(ever_top)].sort_values(["organization", "month"]).reset_index(drop=True)


def latest_rating_per_model(monthly: pd.DataFrame) -> pd.DataFrame:
    """The last rating each model received (used to compare with training compute)."""
    return (
        monthly.sort_values("month")
        .groupby("model_name", as_index=False)
        .last()
        [["model_name", "organization", "access_group", "rating", "ci_width", "vote_count", "month"]]
        .rename(columns={"month": "last_seen_month"})
    )
