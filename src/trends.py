"""Growth-rate summary for training compute.

This is ordinary least squares on a log scale (the same as adding an
exponential trendline in a spreadsheet). It is a descriptive summary of the
scatter plot, not a predictive model.
"""

import numpy as np
import pandas as pd


def doubling_time(df: pd.DataFrame, x: str = "decimal_year", y: str = "training_compute_flop") -> dict:
    """Fit log2(y) = a + b * x. Doubling time in months = 12 / b."""
    data = df[[x, y]].dropna()
    data = data[data[y] > 0]
    if len(data) < 5:
        return {"n": len(data), "doubling_months": np.nan, "growth_per_year": np.nan,
                "slope": np.nan, "intercept": np.nan}
    slope, intercept = np.polyfit(data[x], np.log2(data[y]), 1)
    return {
        "n": int(len(data)),
        "slope": float(slope),
        "intercept": float(intercept),
        "doubling_months": float(12 / slope) if slope > 0 else np.nan,
        "growth_per_year": float(2 ** slope),
    }


def trend_line(fit: dict, x_min: float, x_max: float, points: int = 50) -> pd.DataFrame:
    xs = np.linspace(x_min, x_max, points)
    return pd.DataFrame({"decimal_year": xs, "trend_flop": 2 ** (fit["intercept"] + fit["slope"] * xs)})
