"""Shared settings: paths, source URLs, column names and colours.

Everything that might need changing lives here, so the rest of the code
never hard-codes a path or a colour.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# ---------------------------------------------------------------- paths
RAW_DIR = ROOT / "data" / "raw"
SAMPLE_RAW_DIR = ROOT / "data" / "sample_raw"     # synthetic test data only
PROCESSED_DIR = ROOT / "data" / "processed"
REFERENCE_DIR = ROOT / "data" / "reference"       # hand-made lookup tables

EPOCH_FILE = "epoch/notable_ai_models.csv"
ARENA_FILE = "arena/text_full.parquet"
SAMPLE_MARKER = "SAMPLE_DATA.txt"                 # present only in synthetic raw dirs

MANUAL_MATCHES_FILE = REFERENCE_DIR / "manual_model_matches.csv"
COUNTRY_REGION_FILE = REFERENCE_DIR / "country_region.csv"

# ---------------------------------------------------------------- sources
EPOCH_URL = "https://epoch.ai/data/notable_ai_models.csv"
EPOCH_PAGE = "https://epoch.ai/data/ai-models"
ARENA_HF_DATASET = "lmarena-ai/leaderboard-dataset"
ARENA_HF_SUBSET = "text"
ARENA_HF_SPLIT = "full"
ARENA_PAGE = "https://huggingface.co/datasets/lmarena-ai/leaderboard-dataset"

# ---------------------------------------------------------------- Epoch columns
# Exact names from Epoch's "Records" documentation. If Epoch renames a column,
# change it here only.
EPOCH_COLUMNS = {
    "Model": "model",
    "Organization": "organization",
    "Publication date": "publication_date",
    "Domain": "domain",
    "Country (of organization)": "country",
    "Organization categorization": "org_type",
    "Parameters": "parameters",
    "Training compute (FLOP)": "training_compute_flop",
    "Training compute cost (2023 USD)": "training_cost_usd_2023",
    "Model accessibility": "accessibility",
    "Frontier model": "frontier_model",
    "Confidence": "confidence",
}
EPOCH_REQUIRED = ["Model", "Organization", "Publication date", "Training compute (FLOP)"]

# ---------------------------------------------------------------- Arena columns
ARENA_REQUIRED = [
    "model_name", "organization", "license", "rating",
    "rating_lower", "rating_upper", "vote_count", "category",
    "leaderboard_publish_date",
]
ARENA_PREFERRED_CATEGORY = "overall"
# Before Dec 2023 the leaderboard history contains no GPT-4 or Claude (PaLM-2 is the
# only closed model), so open-vs-closed and "who leads" comparisons start here.
ARENA_COMPARISON_START = "2023-12-01"

# ---------------------------------------------------------------- analysis settings
TREND_START_YEAR = 2010          # deep-learning era, used for the doubling-time fit
TOP_N_ORGS_BUMP = 8              # organisations shown in the leadership bump chart
FUZZY_MATCH_CUTOFF = 0.88        # difflib ratio needed for an automatic fuzzy match

# ---------------------------------------------------------------- colours
# Validated categorical slots (blue / orange) for the open-vs-closed split,
# neutral greys for "unknown" and context marks. Used everywhere so a colour
# always means the same thing.
ACCESS_COLORS = {
    "Open": "#257de0",
    "Closed": "#f47230",
    "Unreleased": "#9c9c9c",
    "Unknown": "#c8c8c8",
}
ACCESS_ORDER = ["Open", "Closed", "Unreleased", "Unknown"]
HIGHLIGHT = "#191919"
MUTED = "#d0d0d0"
TEXT_SECONDARY = "#666666"
SEQUENTIAL_BLUES = [
    "#f4f8fd", "#cce3fd", "#9dc8f7", "#6aabf1", "#338ced",
    "#2370cd", "#1757ac", "#0e3d7e",
]
