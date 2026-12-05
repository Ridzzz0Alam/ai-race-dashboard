"""Download the two real datasets into data/raw/.

Run from the project root:
    python scripts/fetch_data.py

1. Epoch AI - Notable AI models (CSV, CC BY)      -> data/raw/epoch/notable_ai_models.csv
2. Arena    - text leaderboard history (CC BY 4.0) -> data/raw/arena/text_full.parquet
              via the Hugging Face `datasets` package (subset 'text', split 'full')
"""

import sys
import urllib.request
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src import config  # noqa: E402


def fetch_epoch() -> None:
    target = config.RAW_DIR / config.EPOCH_FILE
    target.parent.mkdir(parents=True, exist_ok=True)
    print(f"1) Epoch AI  <- {config.EPOCH_URL}")
    req = urllib.request.Request(config.EPOCH_URL, headers={"User-Agent": "student-dataviz-project"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        target.write_bytes(resp.read())
    print(f"   saved {target.relative_to(config.ROOT)} ({target.stat().st_size / 1e6:.1f} MB)")


def fetch_arena() -> None:
    target = config.RAW_DIR / config.ARENA_FILE
    target.parent.mkdir(parents=True, exist_ok=True)
    print(f"2) Arena     <- huggingface.co/datasets/{config.ARENA_HF_DATASET} "
          f"(subset '{config.ARENA_HF_SUBSET}', split '{config.ARENA_HF_SPLIT}')")
    try:
        from datasets import load_dataset
    except ImportError:
        sys.exit("   The `datasets` package is missing: pip install -r requirements.txt")
    ds = load_dataset(config.ARENA_HF_DATASET, config.ARENA_HF_SUBSET, split=config.ARENA_HF_SPLIT)
    df = ds.to_pandas()
    df.to_parquet(target, index=False)
    print(f"   saved {target.relative_to(config.ROOT)} ({len(df):,} rows, "
          f"latest leaderboard {df['leaderboard_publish_date'].max()})")


if __name__ == "__main__":
    print(f"Downloading on {date.today().isoformat()} - note this date in your README.\n")
    fetch_epoch()
    fetch_arena()
    print("\nDone. Next: python -m src.prepare")
