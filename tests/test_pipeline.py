"""Smoke tests. Run with:  python -m pytest -q

They build the synthetic sample, run the full pipeline on it and render every
dashboard view with several filter combinations, so a broken change is caught
before the demo. They never touch data/raw/ (the real data).
"""

import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.match_models import normalize  # noqa: E402


@pytest.mark.parametrize("arena, epoch", [
    ("claude-3-5-sonnet-20240620", "Claude 3.5 Sonnet"),
    ("llama-3.1-405b-instruct", "Llama 3.1-405B"),
    ("gpt-4o-2024-05-13", "GPT-4o"),
    ("gemini-1.5-pro-exp-0827", "Gemini 1.5 Pro"),
    ("qwen2.5-72b-instruct", "Qwen2.5-72B"),
])
def test_normalize_matches_known_pairs(arena, epoch):
    assert normalize(arena) == normalize(epoch)


def test_normalize_keeps_versions_apart():
    assert normalize("gpt-4") != normalize("gpt-4o")
    assert normalize("llama-3.1-70b") != normalize("llama-3.1-405b")


@pytest.fixture(scope="module")
def processed():
    subprocess.run([sys.executable, "scripts/make_sample_data.py"], cwd=ROOT, check=True)
    subprocess.run([sys.executable, "-m", "src.prepare", "--sample"], cwd=ROOT, check=True)
    return ROOT / "data" / "processed"


def test_outputs_exist_and_are_clean(processed):
    models = pd.read_parquet(processed / "models.parquet")
    assert models["model"].is_unique
    assert models["publication_date"].notna().all()
    assert (models["parameters"].dropna() > 0).all()
    assert set(models["access_group"]) <= {"Open", "Closed", "Unreleased", "Unknown"}
    monthly = pd.read_parquet(processed / "arena_monthly.parquet")
    assert not monthly.duplicated(["month", "model_name"]).any()


def test_dashboard_views_render(processed):
    import app.app as dash
    years = (dash.YEAR_MIN, dash.YEAR_MAX)
    combos = [
        (years, dash.config.ACCESS_ORDER, [], [], "All domains", False),
        (years, ["Open"], ["Europe"], [], "Language models only", False),
        (years, ["Closed"], [], [], "All domains", True),
        ((2010, 2010), ["Unknown"], ["China"], [], "All domains", True),   # likely empty
    ]
    some_model = dash.MODELS["model"].iloc[-1]
    for args in combos:
        df = dash.filter_models(*args)
        for view in (dash.tiles(df), dash.q1_scaling(df, some_model), dash.q2_heatmaps(df),
                     dash.explorer(df), dash.q4_compute_quality(args[1], some_model)):
            view.get_root()          # forces Bokeh rendering; raises on errors
    dash.q2_bump(dash.w_bump_org.value).get_root()
    dash.q3_open_closed().get_root()
    dash.sources_tab().get_root()
