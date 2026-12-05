"""Match Arena model names to Epoch model names.

The two sources name the same model differently, e.g.
    Arena: 'claude-3-5-sonnet-20240620'   Epoch: 'Claude 3.5 Sonnet'
    Arena: 'llama-3.1-405b-instruct'      Epoch: 'Llama 3.1-405B'

Strategy (each step only for names still unmatched):
1. manual   - hand-checked pairs in data/reference/manual_model_matches.csv
2. exact    - identical after normalisation
3. fuzzy    - very similar after normalisation (difflib ratio >= cutoff),
              only among Epoch names sharing the same first word
Everything else stays unmatched and is reported, never guessed.
"""

import difflib
import re

import pandas as pd

from src import config

DROP_SUFFIXES = {
    "instruct", "chat", "preview", "latest", "exp", "experimental",
    "it", "hf", "turbo-preview", "online", "beta",
}


def normalize(name: str) -> str:
    """Lower-case, unify separators, remove date stamps and release suffixes."""
    if not isinstance(name, str):
        return ""
    s = name.lower().strip()
    s = re.sub(r"\(.*?\)", " ", s)                 # drop bracketed notes
    s = re.sub(r"[^a-z0-9]+", "-", s)              # any separator -> '-'
    s = re.sub(r"-(\d{4})-(\d{2})-(\d{2})", "", s)  # full dates anywhere
    s = re.sub(r"-\d{8}", "", s)
    parts = [p for p in s.split("-") if p]
    # strip trailing date fragments and release suffixes (repeat: '...-instruct-0613')
    changed = True
    while parts and changed:
        changed = False
        if parts[-1] in DROP_SUFFIXES:
            parts.pop(); changed = True
        elif re.fullmatch(r"[0-2]\d{3}", parts[-1]) and len(parts) > 1:  # MMDD / YYMM date stamps
            parts.pop(); changed = True
    return "-".join(parts)


def _numbers(norm_name: str) -> list:
    """All number tokens in a normalised name, e.g. 'llama-3-1-405b' -> ['3', '1', '405']."""
    return re.findall(r"\d+", norm_name)


def load_manual() -> pd.DataFrame:
    path = config.MANUAL_MATCHES_FILE
    if not path.exists():
        return pd.DataFrame(columns=["arena_model_name", "epoch_model"])
    table = pd.read_csv(path, comment="#", dtype="string").dropna(subset=["arena_model_name"])
    return table


def match(arena_names: pd.Series, epoch_names: pd.Series,
          cutoff: float = config.FUZZY_MATCH_CUTOFF) -> pd.DataFrame:
    arena_unique = pd.Series(arena_names.dropna().unique(), dtype="string")
    epoch_unique = pd.Series(epoch_names.dropna().unique(), dtype="string")

    epoch_norm = {}
    for name in epoch_unique:
        epoch_norm.setdefault(normalize(name), name)
    by_first_word = {}
    for norm in epoch_norm:
        by_first_word.setdefault(norm.split("-")[0], []).append(norm)

    manual = load_manual()
    manual_map = dict(zip(manual["arena_model_name"], manual["epoch_model"]))

    rows = []
    for a in arena_unique:
        a_norm = normalize(a)
        row = {"arena_model_name": a, "arena_normalized": a_norm,
               "epoch_model": pd.NA, "method": "unmatched", "score": pd.NA}
        if a in manual_map:
            target = manual_map[a]
            if pd.notna(target) and target in set(epoch_unique):
                row.update(epoch_model=target, method="manual", score=1.0)
            else:
                row.update(method="manual-excluded")
        elif a_norm in epoch_norm:
            row.update(epoch_model=epoch_norm[a_norm], method="exact", score=1.0)
        else:
            candidates = by_first_word.get(a_norm.split("-")[0], [])
            # version numbers must agree exactly: 'nova-6-5' must never match 'nova-6-0'
            candidates = [c for c in candidates if _numbers(c) == _numbers(a_norm)]
            best = difflib.get_close_matches(a_norm, candidates, n=1, cutoff=cutoff)
            if best:
                score = difflib.SequenceMatcher(None, a_norm, best[0]).ratio()
                row.update(epoch_model=epoch_norm[best[0]], method="fuzzy", score=round(score, 3))
        rows.append(row)
    return pd.DataFrame(rows).sort_values(["method", "arena_model_name"]).reset_index(drop=True)
