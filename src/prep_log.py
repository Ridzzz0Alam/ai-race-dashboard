"""A tiny logger that records every data-preparation step.

Each step stores the row count before and after plus a plain-English note.
The log is saved to data/processed/prep_log.csv and shown in the dashboard's
"Data & sources" tab, so every cleaning decision is visible and explainable.
"""

from dataclasses import dataclass, field

import pandas as pd


@dataclass
class PrepLog:
    steps: list = field(default_factory=list)

    def add(self, dataset: str, step: str, before: int, after: int, note: str = "") -> None:
        self.steps.append(
            {
                "dataset": dataset,
                "step": step,
                "rows_before": int(before),
                "rows_after": int(after),
                "rows_removed": int(before) - int(after),
                "note": note,
            }
        )

    def to_frame(self) -> pd.DataFrame:
        return pd.DataFrame(self.steps)

    def print(self) -> None:
        for s in self.steps:
            change = f"-{s['rows_removed']}" if s["rows_removed"] else "  0"
            print(f"  [{s['dataset']:<6}] {s['step']:<38} {s['rows_after']:>9,} rows ({change})  {s['note']}")
