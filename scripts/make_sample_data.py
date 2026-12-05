"""Generate SYNTHETIC raw files for testing the pipeline and dashboard.

!! These numbers are invented. They have the same columns and the same kinds
!! of mess as the real files so the code can be tested without a download.
!! NEVER present results from this data. The dashboard shows a red banner
!! whenever it is running on sample data.

Run:  python scripts/make_sample_data.py      -> data/sample_raw/
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src import config  # noqa: E402

rng = np.random.default_rng(42)

ORGS = {  # fictional organisation -> (country, typical accessibility)
    "Northwind Labs": ("United States of America", "API access"),
    "Bluepeak AI": ("United States of America", "API access"),
    "Cedar Research": ("United States of America", "Open weights (unrestricted)"),
    "Lotus Intelligence": ("China", "Open weights (restricted use)"),
    "Jade Compute": ("China", "API access"),
    "Alpine Models": ("France", "Open weights (unrestricted)"),
    "Thames AI": ("United Kingdom of Great Britain and Northern Ireland", "API access"),
    "Maple University": ("Canada", "Open weights (non-commercial)"),
    "Harbor Collective": ("United States of America,Germany", "Open weights (unrestricted)"),
}
FAMILIES = ["Nova", "Atlas", "Quill", "Orion", "Lumen", "Vega", "Tern", "Sable", "Kite"]
DOMAINS = ["Language", "Language", "Language", "Vision", "Multimodal,Language", "Games", "Biology"]


def make_epoch(n: int = 650) -> pd.DataFrame:
    years = np.sort(rng.uniform(2010, 2026.85, n))
    rows = []
    for i, y in enumerate(years):
        org = rng.choice(list(ORGS))
        country, access = ORGS[org]
        fam = FAMILIES[list(ORGS).index(org)]
        version = f"{1 + int((y - 2010) / 2.5)}.{rng.integers(0, 6)}"
        size = int(rng.choice([7, 13, 34, 70, 180, 400]))
        name = f"{fam} {version} {size}B" if y > 2018 else f"{fam}-Net {i}"
        log_c = 17.0 + 0.62 * (y - 2012) + rng.normal(0, 0.9)   # ~4x per year with noise
        compute = 10 ** log_c
        params = size * 1e9 if y > 2018 else 10 ** (6 + 0.35 * (y - 2010) + rng.normal(0, 0.6))
        # closed models disclose compute less often (missing-not-at-random, like the real data)
        if "API" in access and rng.random() < 0.55:
            compute = np.nan
        if rng.random() < 0.12:
            access = rng.choice(["Unreleased", "Hosted access (no API)", ""])
        rows.append({
            "Model": name,
            "Organization": org if rng.random() > 0.08 else f"{org},Maple University",
            "Publication date": pd.Timestamp("2010-01-01") + pd.Timedelta(days=(y - 2010) * 365.25),
            "Domain": rng.choice(DOMAINS),
            "Country (of organization)": country,
            "Organization categorization": "Industry" if "Univ" not in org else "Academia",
            "Parameters": params,
            "Training compute (FLOP)": compute,
            "Training compute cost (2023 USD)": compute / 2.5e17 if compute == compute else np.nan,
            "Model accessibility": access,
            "Frontier model": bool(log_c > 17 + 0.62 * (y - 2012) + 0.9),
            "Confidence": rng.choice(["Confident", "Likely", "Speculative"]),
        })
    df = pd.DataFrame(rows)
    df["Publication date"] = df["Publication date"].dt.strftime("%Y-%m-%d")
    # realistic mess the cleaning code must handle
    df["Training compute (FLOP)"] = df["Training compute (FLOP)"].map(lambda v: "" if v != v else f"{v:.3e}")
    df.loc[rng.choice(n, 4, replace=False), "Publication date"] = "unknown"
    df.loc[rng.choice(n, 3, replace=False), "Parameters"] = -1
    df = pd.concat([df, df.sample(5, random_state=1)])             # duplicates
    return df


def make_arena() -> pd.DataFrame:
    months = pd.date_range("2023-05-01", "2026-11-01", freq="MS")
    models = []
    for org, (_, access) in ORGS.items():
        fam = FAMILIES[list(ORGS).index(org)]
        open_model = "Open weights" in access
        for k, start in enumerate(months[:: rng.integers(4, 7)]):
            t = (start - months[0]).days / 365.25
            version = f"{4 + k // 2}-{k % 2 * 5}"
            base = 1080 + 95 * t + rng.normal(0, 25) - (90 - 25 * t if open_model else 0)
            models.append({
                "name": f"{fam.lower()}-{version}-{rng.choice([70, 180, 400])}b-instruct-{start:%Y%m%d}",
                "org": org,
                "license": rng.choice(["Apache 2.0", "MIT", "Custom open"]) if open_model else "Proprietary",
                "start": start,
                "base": base,
            })
    rows = []
    for m in months:
        for publish in [m + pd.Timedelta(days=5), m + pd.Timedelta(days=20)]:
            for mod in models:
                if mod["start"] <= m:
                    for cat, shift in [("overall", 0), ("coding", 15)]:
                        r = mod["base"] + shift + rng.normal(0, 4)
                        ci = float(rng.uniform(4, 15))
                        rows.append({
                            "model_name": mod["name"], "organization": mod["org"],
                            "license": mod["license"], "rating": r,
                            "rating_lower": r - ci / 2, "rating_upper": r + ci / 2,
                            "variance": (ci / 4) ** 2, "vote_count": int(rng.integers(800, 40000)),
                            "rank": 0, "category": cat,
                            "leaderboard_publish_date": publish.strftime("%Y-%m-%d"),
                        })
    return pd.DataFrame(rows)


if __name__ == "__main__":
    out = config.SAMPLE_RAW_DIR
    (out / "epoch").mkdir(parents=True, exist_ok=True)
    (out / "arena").mkdir(parents=True, exist_ok=True)
    (out / config.SAMPLE_MARKER).write_text(
        "SYNTHETIC DATA - generated by scripts/make_sample_data.py for testing only.\n"
    )
    epoch = make_epoch()
    arena = make_arena()
    epoch.to_csv(out / config.EPOCH_FILE, index=False)
    arena.to_parquet(out / config.ARENA_FILE, index=False)
    print(f"Synthetic sample written to {out.relative_to(config.ROOT)}/ "
          f"({len(epoch)} model rows, {len(arena):,} leaderboard rows)")
