"""The AI Race - interactive dashboard (Panel + hvPlot/HoloViews, Bokeh backend).

Run from the project root:
    panel serve app/app.py --show --autoreload

Reads only data/processed/ (produce it with `python -m src.prepare`).

Structure
    sidebar   global filters (years, open/closed, region, organisation, domain, frontier)
              + a searchable "highlight a model" box
    header    four stat tiles that follow the filters
    tabs      Q1 scaling | Q2 who leads | Q3 open vs closed | Q4 compute vs quality
              | model explorer | data & sources
"""

import json
import sys
from pathlib import Path

import holoviews as hv
import hvplot.pandas  # noqa: F401  (registers .hvplot on DataFrames)
import numpy as np
import pandas as pd
import panel as pn

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src import config, trends  # noqa: E402

# The template's light/dark toggle reloads the page with ?theme=dark; pn.config.theme reads it per session.
# All custom colours come from this palette so the cards and charts follow the theme instead of staying white.
DARK = pn.config.theme == "dark"
UI = dict(
    ink="#e2e8f0" if DARK else "#0f172a",        # main text, KPI values, trend line
    text="#cbd5e1" if DARK else "#1e293b",       # body text in story callouts
    muted="#94a3b8" if DARK else "#475569",      # secondary text, labels
    surface="#1e293b" if DARK else "#ffffff",    # cards and sidebar
    canvas="#0f172a" if DARK else "#f6f8fb",     # page background
    border="#334155" if DARK else "#e5e9f0",
    track="#334155" if DARK else "#eceff4",      # empty part of the ratio bar
    gap_fill="#3a4250" if DARK else "#efefef",   # shaded open-vs-closed gap (neutral grey, not a category colour)
    pill_open="#1d3a5c" if DARK else "#eef4fc",
    pill_closed="#4a2a1a" if DARK else "#fef1ea",
    pill_grey="#334155" if DARK else "#f1f3f5",
    pill_grey_text="#cbd5e1" if DARK else "#555555",
)

RAW_CSS = f"""
:root {{
    --ai-navy: {UI['ink']};
    --ai-surface: {UI['surface']};
    --ai-canvas: {UI['canvas']};
    --ai-border: {UI['border']};
    --ai-text: {UI['text']};
    --ai-muted: {UI['muted']};
    --ai-open: {config.ACCESS_COLORS['Open']};
    --ai-closed: {config.ACCESS_COLORS['Closed']};
}}
body, .bk-root {{
    background-color: var(--ai-canvas) !important;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Inter, Roboto, sans-serif;
}}
#header {{
    border-bottom: 3px solid transparent !important;
    border-image: linear-gradient(90deg, var(--ai-open) 0%, var(--ai-closed) 100%) 1 !important;
}}
#sidebar {{
    background-color: var(--ai-surface) !important;
    border-right: 1px solid var(--ai-border) !important;
}}
.ai-card {{
    background: var(--ai-surface);
    border: 1px solid var(--ai-border);
    border-radius: 12px;
    padding: 14px 16px;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
}}
.ai-kpi {{
    background: var(--ai-surface);
    border: 1px solid var(--ai-border);
    border-radius: 12px;
    padding: 14px 16px 12px 16px;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
    position: relative;
    overflow: hidden;
}}
.ai-kpi-stripe {{
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 3.5px;
}}
.ai-kpi-label {{
    font-size: 11px;
    font-weight: 600;
    color: var(--ai-muted);
    text-transform: uppercase;
    letter-spacing: 0.06em;
    margin-bottom: 4px;
}}
.ai-kpi-value {{
    font-size: 28px;
    font-weight: 700;
    color: var(--ai-navy);
    line-height: 1.15;
    font-variant-numeric: tabular-nums;
}}
.ai-kpi-note {{
    font-size: 12px;
    color: var(--ai-muted);
    margin-top: 4px;
    display: flex;
    align-items: center;
    gap: 6px;
    flex-wrap: wrap;
}}
.ai-pill {{
    display: inline-block;
    padding: 1px 7px;
    border-radius: 999px;
    font-size: 11px;
    font-weight: 600;
    background: {UI['pill_open']};
    color: var(--ai-open);
}}
.ai-pill-orange {{
    background: {UI['pill_closed']};
    color: var(--ai-closed);
}}
.ai-pill-grey {{
    background: {UI['pill_grey']};
    color: {UI['pill_grey_text']};
}}
.ai-ratio-bar {{
    display: flex;
    height: 5px;
    border-radius: 999px;
    overflow: hidden;
    background: {UI['track']};
    margin-top: 8px;
}}
.ai-story {{
    background: var(--ai-surface);
    border: 1px solid var(--ai-border);
    border-left: 4px solid var(--ai-open);
    border-radius: 10px;
    padding: 10px 14px;
    margin-bottom: 6px;
    font-size: 13.5px;
    color: var(--ai-text);
    line-height: 1.45;
}}
.ai-story-tag {{
    display: inline-block;
    font-size: 10.5px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--ai-open);
    margin-right: 8px;
}}
.ai-sidebar-section {{
    font-size: 11px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: var(--ai-muted);
    margin: 6px 0 2px 0;
}}
.ai-legend-row {{
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    font-size: 11.5px;
    color: var(--ai-muted);
    margin-top: -4px;
    margin-bottom: 4px;
}}
.ai-dot {{
    display: inline-block;
    width: 9px;
    height: 9px;
    border-radius: 50%;
    margin-right: 4px;
    vertical-align: middle;
}}
"""

pn.extension("tabulator", sizing_mode="stretch_width", notifications=True, raw_css=[RAW_CSS])
hv.extension("bokeh")


def _clean_toolbar(plot, _element):
    """Hide the Bokeh logo and auto-hide the toolbar until the user hovers over a chart."""
    plot.state.toolbar.logo = None
    plot.state.toolbar.autohide = True


C = config.ACCESS_COLORS
HVP = dict(responsive=True, height=430)          # passed to every .hvplot call
PLOT = dict(responsive=True, height=430, toolbar="above", fontscale=1.05,
            show_grid=True, gridstyle={"grid_line_alpha": 0.22}, hooks=[_clean_toolbar])


# ------------------------------------------------------------------ data
def _object_strings(df: pd.DataFrame) -> pd.DataFrame:
    """Bokeh/hvPlot are happiest with plain object columns instead of pandas 'string' dtype."""
    return df.astype({c: object for c in df.columns if str(df[c].dtype) in ("string", "str")})


def load():
    d = config.PROCESSED_DIR
    if not (d / "models.parquet").exists():
        raise SystemExit("No processed data found. Run: python -m src.prepare")
    data = {name: _object_strings(pd.read_parquet(d / f"{name}.parquet"))
            for name in ["models", "arena_monthly", "open_vs_closed", "org_rank", "joined"]}
    data["matches"] = pd.read_csv(d / "model_matches.csv")
    data["log"] = pd.read_csv(d / "prep_log.csv")
    data["meta"] = json.loads((d / "metadata.json").read_text())
    return data


DATA = load()
MODELS = DATA["models"]
META = DATA["meta"]
YEAR_MIN, YEAR_MAX = int(MODELS["year"].min()), int(MODELS["year"].max())

# ------------------------------------------------------------------ widgets
w_years = pn.widgets.IntRangeSlider(label="Release years", start=YEAR_MIN, end=YEAR_MAX,
                                    value=(max(YEAR_MIN, 2012), YEAR_MAX), step=1)
w_access = pn.widgets.CheckBoxGroup(label="Access", options=config.ACCESS_ORDER,
                                    value=config.ACCESS_ORDER, inline=False)
w_region = pn.widgets.MultiChoice(label="Region (empty = all)", options=sorted(MODELS["region"].unique()))
w_org = pn.widgets.MultiChoice(label="Organisation (type to search, empty = all)",
                               options=sorted(MODELS["lead_organization"].dropna().unique()))
w_domain = pn.widgets.Select(label="Domain", options=["All domains", "Language models only"]
                             + sorted(MODELS["primary_domain"].unique()))
w_frontier = pn.widgets.Checkbox(label="Frontier models only (top 5 compute at release)")
w_highlight = pn.widgets.AutocompleteInput(
    name="Highlight a model (type to search)", options=sorted(MODELS["model"].unique()),
    case_sensitive=False, search_strategy="includes", placeholder="e.g. a model name", restrict=True,
)
w_reset = pn.widgets.Button(label="Reset all filters", button_type="default", sizing_mode="stretch_width")

# 1-click story presets for quick exploration and live demos
w_preset_frontier = pn.widgets.Button(label="Frontier race (2020+)", button_type="primary",
                                      button_style="outline", sizing_mode="stretch_width")
w_preset_open = pn.widgets.Button(label="Open-weights surge", button_type="primary",
                                  button_style="outline", sizing_mode="stretch_width")
w_preset_uschina = pn.widgets.Button(label="US vs China", button_type="primary",
                                     button_style="outline", sizing_mode="stretch_width")


def _reset(_=None):
    w_years.value = (max(YEAR_MIN, 2012), YEAR_MAX)
    w_access.value = config.ACCESS_ORDER
    w_region.value, w_org.value = [], []
    w_domain.value, w_frontier.value, w_highlight.value = "All domains", False, ""


def _preset_frontier(_):
    _reset()
    w_years.value = (max(YEAR_MIN, 2020), YEAR_MAX)
    w_frontier.value = True


def _preset_open(_):
    _reset()
    w_access.value = ["Open"]
    w_domain.value = "Language models only"


def _preset_uschina(_):
    _reset()
    available = set(w_region.options)
    w_region.value = [r for r in ("United States", "China") if r in available]


w_reset.on_click(_reset)
w_preset_frontier.on_click(_preset_frontier)
w_preset_open.on_click(_preset_open)
w_preset_uschina.on_click(_preset_uschina)


def filter_models(years, access, regions, orgs, domain, frontier):
    df = MODELS[MODELS["year"].between(*years) & MODELS["access_group"].isin(access)]
    if regions:
        df = df[df["region"].isin(regions)]
    if orgs:
        df = df[df["lead_organization"].isin(orgs)]
    if domain == "Language models only":
        df = df[df["is_language_model"]]
    elif domain != "All domains":
        df = df[df["primary_domain"] == domain]
    if frontier:
        df = df[df["frontier_model"]]
    return df


filtered = pn.bind(filter_models, w_years, w_access, w_region, w_org, w_domain, w_frontier)


def empty(msg="No models match the current filters."):
    return pn.pane.Alert(msg, alert_type="light")


def story_banner(tag, text, accent=None):
    """Compact editorial 1-line takeaway banner placed at the top of each tab."""
    color = accent or config.ACCESS_COLORS["Open"]
    return pn.pane.HTML(
        f"""<div class="ai-story" style="border-left-color:{color}">
            <span class="ai-story-tag" style="color:{color}">{tag}</span>{text}
        </div>""",
        sizing_mode="stretch_width",
    )


# ------------------------------------------------------------------ stat tiles
def tile(value, label, note="", stripe="#0f172a", extra_html=""):
    return pn.pane.HTML(
        f"""<div class="ai-kpi">
        <div class="ai-kpi-stripe" style="background:{stripe}"></div>
        <div class="ai-kpi-label">{label}</div>
        <div class="ai-kpi-value">{value}</div>
        <div class="ai-kpi-note">{note}</div>
        {extra_html}
        </div>""",
        sizing_mode="stretch_width",
    )


def tiles(df):
    fit = trends.doubling_time(df[df["year"] >= config.TREND_START_YEAR])
    dbl = f"{fit['doubling_months']:.1f} mo" if np.isfinite(fit["doubling_months"]) else "n/a"
    if fit["n"] >= 5 and np.isfinite(fit["growth_per_year"]):
        growth = f'<span class="ai-pill">≈ {fit["growth_per_year"]:.1f}× / yr</span><span>n = {fit["n"]}</span>'
    else:
        growth = '<span class="ai-pill ai-pill-grey">too few models</span>'

    # Mini stacked bar showing the Open / Closed / Other composition of the filtered view
    if len(df):
        open_pct = (df["access_group"] == "Open").mean() * 100
        closed_pct = (df["access_group"] == "Closed").mean() * 100
        other_pct = max(0.0, 100.0 - open_pct - closed_pct)
        ratio_bar = (
            f'<div class="ai-ratio-bar" title="Open {open_pct:.0f}% · Closed {closed_pct:.0f}% · Other {other_pct:.0f}%">'
            f'<div style="width:{open_pct:.1f}%;background:{C["Open"]}"></div>'
            f'<div style="width:{closed_pct:.1f}%;background:{C["Closed"]}"></div>'
            f'<div style="width:{other_pct:.1f}%;background:#cbd5e1"></div></div>'
        )
    else:
        ratio_bar = ""

    undisclosed = 1 - df["compute_disclosed"].mean() if len(df) else np.nan
    ovc = DATA["open_vs_closed"].dropna(subset=["gap"])
    last = ovc.iloc[-1] if len(ovc) else None
    first = ovc.iloc[0] if len(ovc) else None
    gap = f"{last['gap']:.0f} pts" if last is not None else "n/a"
    if last is not None and first is not None:
        arrow = "↓" if last["gap"] <= first["gap"] else "↑"
        gap_note = (f'<span class="ai-pill ai-pill-orange">{arrow} from {first["gap"]:.0f} pts</span>'
                    f'<span>Arena, {last["month"]:%b %Y}</span>')
    else:
        gap_note = ""

    return pn.Row(
        tile(f"{len(df):,}", "Models in view", f"of {len(MODELS):,} notable models",
             stripe=UI["ink"], extra_html=ratio_bar),
        tile(dbl, "Compute doubling time", growth, stripe=C["Open"]),
        tile(f"{undisclosed:.0%}" if len(df) else "n/a", "Compute not disclosed",
             "kept & flagged, not imputed", stripe="#9c9c9c"),
        tile(gap, "Closed − open gap (latest)", gap_note,
             stripe=f"linear-gradient(90deg, {C['Closed']} 0%, {C['Open']} 100%)"),
    )


# ------------------------------------------------------------------ Q1 scaling
def q1_scaling(df, highlight):
    pts = df.dropna(subset=["training_compute_flop"]).copy()
    if len(pts) < 2:
        return empty("Not enough models with a compute estimate for these filters.")
    hover = ["model", "lead_organization", "region", "access_group", "parameters", "training_cost_usd_2023"]
    ls = hv.link_selections.instance(unselected_alpha=0.12)

    over_time = pts.hvplot.scatter(**HVP,
        x="publication_date", y="training_compute_flop", c="access_group", cmap=C, logy=True,
        hover_cols=hover, size=40, alpha=0.8, line_color="white", line_width=0.5,
        xlabel="Release date", ylabel="Training compute (FLOP, log scale)",
        title="Q1 · How fast is training compute growing?", legend="top_left",
    )
    size_vs_compute = pts.dropna(subset=["parameters"]).hvplot.scatter(**HVP,
        x="parameters", y="training_compute_flop", c="access_group", cmap=C, logx=True, logy=True,
        hover_cols=hover, size=30, alpha=0.8, line_color="white", line_width=0.5,
        xlabel="Parameters (log scale)", ylabel="Training compute (FLOP, log scale)",
        title="Bigger models, more compute", legend=False,
    )
    linked = ls(over_time + size_vs_compute)
    left, right = linked[0], linked[1] if len(linked) > 1 else linked[0]

    fit = trends.doubling_time(pts[pts["year"] >= config.TREND_START_YEAR])
    if np.isfinite(fit.get("doubling_months", np.nan)):
        x0 = max(pts["decimal_year"].min(), config.TREND_START_YEAR)
        line = trends.trend_line(fit, x0, pts["decimal_year"].max())
        line["date"] = pd.to_datetime(line["decimal_year"].map(
            lambda y: pd.Timestamp(int(y), 1, 1) + pd.Timedelta(days=(y % 1) * 365.25)))
        trend = hv.Curve(line, "date", "trend_flop", label=f"trend: ×2 every {fit['doubling_months']:.1f} months").opts(
            color=UI["ink"], line_dash="dashed", line_width=2)
        left = left * trend

    hl = pts[pts["model"] == highlight]
    if len(hl):
        ring = hv.Points(hl, ["publication_date", "training_compute_flop"]).opts(
            size=16, fill_alpha=0, line_color=config.HIGHLIGHT, line_width=3)
        label = hv.Labels(hl, ["publication_date", "training_compute_flop"], "model").opts(
            text_font_size="11pt", yoffset=0, text_align="left", xoffset=0, text_color=config.HIGHLIGHT)
        left = left * ring * label

    plots = pn.Row(
        pn.pane.HoloViews(left.opts(**PLOT)),
        pn.pane.HoloViews(right.opts(**PLOT)),
    )

    def selected_table(_expr):
        sel = ls.filter(pts) if ls.selection_expr is not None else pts
        cols = ["model", "lead_organization", "publication_date", "access_group", "region",
                "parameters", "training_compute_flop", "training_cost_usd_2023"]
        return pn.Column(
            pn.pane.Markdown(f"**{len(sel):,} models selected** - drag a box on either chart to select; "
                             "double-click empty space to clear."),
            pn.widgets.Tabulator(sel[cols].assign(publication_date=sel["publication_date"].dt.date)
                                 .sort_values("training_compute_flop", ascending=False),
                                 pagination="local", page_size=8, show_index=False, disabled=True,
                                 formatters={"training_compute_flop": {"type": "money", "precision": 0}}),
        )

    dbl_txt = (f"Training compute doubles roughly every <b>{fit['doubling_months']:.1f} months</b> "
               f"(≈ {fit['growth_per_year']:.1f}× per year across {fit['n']:,} models since {config.TREND_START_YEAR})."
               if np.isfinite(fit.get("doubling_months", np.nan)) else
               "Filter includes too few post-2010 models to estimate a doubling time.")
    banner = story_banner("Q1 · Scaling", dbl_txt + " Drag a box on either scatter to brush linked models below.")

    return pn.Column(banner, plots, pn.bind(selected_table, ls.param.selection_expr))


# ------------------------------------------------------------------ Q2 who leads
w_bump_org = pn.widgets.Select(label="Highlight organisation in the leadership chart",
                               options=sorted(DATA["org_rank"]["organization"].unique()),
                               width=320)
_top = DATA["org_rank"].query("org_rank == 1")["organization"].value_counts()
if len(_top):
    w_bump_org.value = _top.index[0]


def q2_heatmaps(df):
    if not len(df):
        return empty()
    # Order regions and organisations by total count so the biggest producers sit at the top
    region_order = df["region"].value_counts().index.tolist()[::-1]
    by_region = df.groupby(["region", "year"]).size().rename("models").reset_index()
    by_region["region"] = pd.Categorical(by_region["region"], categories=region_order, ordered=True)
    by_region = by_region.sort_values(["region", "year"])
    region_map = by_region.hvplot.heatmap(**HVP,
        x="year", y="region", C="models", cmap=config.SEQUENTIAL_BLUES, colorbar=True,
        xlabel="Release year", ylabel="", title="Q2 · Notable models by region and year",
        hover_cols=["models"], clabel="models",
    ).opts(**PLOT, xrotation=45)

    top_orgs = df["lead_organization"].value_counts().head(12).index.tolist()
    org_order = top_orgs[::-1]
    by_org = (df[df["lead_organization"].isin(top_orgs)]
              .groupby(["lead_organization", "year"]).size().rename("models").reset_index())
    by_org["lead_organization"] = pd.Categorical(by_org["lead_organization"], categories=org_order, ordered=True)
    by_org = by_org.sort_values(["lead_organization", "year"])
    org_map = by_org.hvplot.heatmap(**HVP,
        x="year", y="lead_organization", C="models", cmap=config.SEQUENTIAL_BLUES, colorbar=True,
        xlabel="Release year", ylabel="", title="Top 12 organisations (in current filter)",
        clabel="models",
    ).opts(**PLOT, xrotation=45)

    top_reg = region_order[-1]
    top_org = top_orgs[0] if top_orgs else "n/a"
    banner = story_banner(
        "Q2 · Who leads",
        f"In the current filter, <b>{top_reg}</b> leads by region and <b>{top_org}</b> leads by organisation. "
        "Scroll down for monthly Arena #1 leadership (Arena-only, unaffected by Epoch filters).",
    )
    return pn.Column(banner, pn.Row(pn.pane.HoloViews(region_map), pn.pane.HoloViews(org_map)))


def q2_bump(org):
    ranks = DATA["org_rank"]
    if ranks.empty:
        return empty("No Arena data.")
    curves = []
    for name, g in ranks.groupby("organization"):
        is_sel = name == org
        curves.append(hv.Curve(g, "month", ["org_rank", "model_name", "rating"], label=name).opts(
            color=config.ACCESS_COLORS["Open"] if is_sel else config.MUTED,
            line_width=3.5 if is_sel else 1.5, alpha=1 if is_sel else 0.9, tools=["hover"]))
        curves.append(hv.Scatter(g, "month", ["org_rank", "model_name", "rating"]).opts(
            color=config.ACCESS_COLORS["Open"] if is_sel else config.MUTED,
            size=8 if is_sel else 4, tools=["hover"]))
    # Only the top ranks are readable: lines that fall below rank TOP_N leave the view,
    # and only organisations that end the period inside the view get an end label.
    top_n = config.TOP_N_ORGS_BUMP
    ends = ranks.sort_values("month").groupby("organization").tail(1)
    ends = ends[(ends["org_rank"] <= top_n) & (ends["month"] == ranks["month"].max())]
    labels = hv.Labels(ends, ["month", "org_rank"], "organization").opts(
        text_align="left", xoffset=8 * 24 * 3600 * 1000, text_font_size="9pt", text_color=UI["muted"])
    x_end = ranks["month"].max() + pd.Timedelta(days=120)     # room for the end labels
    return pn.pane.HoloViews(hv.Overlay(curves + [labels]).opts(
        **PLOT, invert_yaxis=True, show_legend=False, ylim=(top_n + 0.5, 0.5),
        title=f"Q2 · Which organisation had the best-rated chatbot each month? (Arena top {top_n}, 1 = best)",
        xlabel="Month", ylabel="Rank among organisations", yticks=list(range(1, top_n + 1)),
        xlim=(ranks["month"].min(), x_end)))


# ------------------------------------------------------------------ Q3 open vs closed
def q3_open_closed():
    d = DATA["open_vs_closed"].dropna(subset=["best_open_rating", "best_closed_rating"])
    if d.empty:
        return empty("No months with both an open and a closed model.")
    gap = hv.Area(d, "month", ["best_open_rating", "best_closed_rating"], label="gap").opts(
        color=UI["gap_fill"], line_alpha=0)
    closed = hv.Curve(d, "month", ["best_closed_rating", "best_closed_model", "best_closed_org", "gap"],
                      label="Best closed model").opts(color=C["Closed"], line_width=2.5, tools=["hover"])
    opened = hv.Curve(d, "month", ["best_open_rating", "best_open_model", "best_open_org", "gap"],
                      label="Best open-weights model").opts(color=C["Open"], line_width=2.5, tools=["hover"])
    main = (gap * closed * opened).opts(
        **PLOT, legend_position="top_left", title="Q3 · Are open models catching up? (best Arena rating each month)",
        xlabel="Month", ylabel="Arena rating (higher = preferred by voters)")
    gap_bars = hv.Area(d, "month", "gap").opts(
        responsive=True, height=230, toolbar="above", color="#9c9c9c", alpha=0.6, line_alpha=0,
        title="Size of the gap (closed − open), rating points", xlabel="Month", ylabel="points",
        tools=["hover"], show_grid=True, gridstyle={"grid_line_alpha": 0.22}, hooks=[_clean_toolbar])
    first, last = d.iloc[0], d.iloc[-1]
    banner = story_banner(
        "Q3 · Open vs closed",
        f"The closed-minus-open Arena gap moved from <b>{first['gap']:.0f} pts</b> ({first['month']:%b %Y}) "
        f"to <b>{last['gap']:.0f} pts</b> ({last['month']:%b %Y}). Arena-only view (unaffected by Epoch sidebar filters).",
        accent=C["Closed"],
    )
    text = ("Arena ratings are relative to the models on the board at the time, so compare gaps, not absolute levels. "
            f"Starts {pd.Timestamp(config.ARENA_COMPARISON_START):%b %Y}: earlier leaderboards in the dataset "
            "contain no GPT-4 or Claude (PaLM-2 is the only closed model), so they cannot answer this question.")
    return pn.Column(banner, pn.pane.HoloViews(main), pn.pane.HoloViews(gap_bars), pn.pane.Markdown(text))


# ------------------------------------------------------------------ Q4 compute vs quality
def q4_compute_quality(access, highlight):
    j = DATA["joined"]
    j = j[j["access_group"].isin(access)].dropna(subset=["training_compute_flop", "rating"])
    if len(j) < 2:
        return empty("Too few models are both on Arena and have a compute estimate for these filters.")
    r = np.corrcoef(np.log10(j["training_compute_flop"].astype(float)), j["rating"])[0, 1]
    pts = j.hvplot.scatter(**HVP,
        x="training_compute_flop", y="rating", c="access_group", cmap=C, logx=True,
        hover_cols=["model_name", "epoch_model", "organization", "ci_width", "vote_count", "method"],
        line_color="white", line_width=0.8, size=140, xlabel="Training compute (FLOP, log scale)",
        ylabel="Latest Arena rating", legend="top_left",
        title=f"Q4 · Does more compute buy a better-rated model?  (r = {r:.2f}, n = {len(j)})",
    )
    bars = hv.ErrorBars(j.assign(err=j["ci_width"] / 2), "training_compute_flop", ["rating", "err"]).opts(
        color="#9c9c9c", line_width=1)
    plot = bars * pts
    hl = j[(j["epoch_model"] == highlight) | (j["model_name"] == highlight)]
    if len(hl):
        plot = plot * hv.Points(hl, ["training_compute_flop", "rating"]).opts(
            size=20, fill_alpha=0, line_color=config.HIGHLIGHT, line_width=3)
    note = (f"Only models present in **both** sources can be plotted: {len(DATA['joined'])} matched "
            f"(see *Data & sources* for how names were matched). Grey whiskers = Arena 95% confidence interval. "
            "Closed labs rarely publish compute, so the closed side is under-represented here.")
    x = j["training_compute_flop"].astype(float)
    plot = plot.opts(**PLOT, xlim=(x.min() / 4, x.max() * 4))
    banner = story_banner(
        "Q4 · Compute vs quality",
        f"Across <b>{len(j)} models</b> with both a compute estimate and an Arena rating, "
        f"the log-compute correlation is <b>r = {r:.2f}</b>. More compute helps, but efficiency and post-training matter too.",
    )
    # linked_axes=False: Q1's y-axis is also training compute, and Panel would otherwise
    # share that axis range with this x-axis (starting it at 1e13, far below the data).
    return pn.Column(banner, pn.pane.HoloViews(plot, linked_axes=False), pn.pane.Markdown(note))


# ------------------------------------------------------------------ explorer
EXPLORER_COLS = ["model", "lead_organization", "publication_date", "region", "access_group",
                 "primary_domain", "parameters", "training_compute_flop", "training_cost_usd_2023",
                 "frontier_model", "confidence"]


def explorer(df):
    table = pn.widgets.Tabulator(
        df[EXPLORER_COLS].sort_values("publication_date", ascending=False)
        .assign(publication_date=lambda t: t["publication_date"].dt.date),
        pagination="local", page_size=15, show_index=False, disabled=True, selectable=1,
        header_filters={"model": {"type": "input", "func": "like", "placeholder": "search"},
                        "lead_organization": {"type": "input", "func": "like", "placeholder": "search"},
                        "region": {"type": "list", "valuesLookup": True},
                        "access_group": {"type": "list", "valuesLookup": True}},
        layout="fit_data_table",
    )

    def on_select(event):
        if event.new:
            w_highlight.value = table.selected_dataframe["model"].iloc[0]
            pn.state.notifications.info(f"Highlighting {w_highlight.value} in Q1 and Q4", duration=2500)

    table.param.watch(on_select, "selection")
    return pn.Column(
        pn.pane.Markdown("Search and filter in the column headers. **Click a row** to highlight that model in Q1 and Q4."),
        table,
    )


# ------------------------------------------------------------------ data & sources
def sources_tab():
    m = META
    md = f"""
### Data sources
| Dataset | Provider | Licence | Coverage in this build |
|---|---|---|---|
| Notable AI Models | [Epoch AI]({config.EPOCH_PAGE}) | CC BY | {m['epoch_models']:,} models, {m['epoch_date_range'][0]} → {m['epoch_date_range'][1]} |
| Text leaderboard history (overall category) | [Arena / LMArena]({config.ARENA_PAGE}) | CC BY 4.0 | {m['arena_months']} monthly snapshots, last leaderboard {m['arena_last_leaderboard']} |

Data prepared on {m['prepared_on']}. Models matched across sources: {m['matched_models']}.

### Limitations
* Epoch's compute figures are often **estimates** (see the *confidence* column).
* {m['compute_undisclosed_share']:.0%} of models have **no compute estimate**; these are mostly closed models, so the gaps are not random.
* Arena ratings measure **human preference**, are relative to the models on the board, and can drift over time.
* Name matching between the sources is automatic plus a manual table; unmatched models are listed below, never guessed.
"""
    log_table = pn.widgets.Tabulator(DATA["log"], show_index=False, disabled=True, layout="fit_data_table")
    match_table = pn.widgets.Tabulator(DATA["matches"], show_index=False, disabled=True, pagination="local",
                                       page_size=10, layout="fit_data_table",
                                       header_filters={"method": {"type": "list", "valuesLookup": True},
                                                       "arena_model_name": {"type": "input", "func": "like"}})
    return pn.Column(pn.pane.Markdown(md), "### Data-preparation log", log_table,
                     "### How Arena names were matched to Epoch", match_table)


# ------------------------------------------------------------------ layout
sidebar_legend = pn.pane.HTML(
    f"""<div class="ai-legend-row">
        <span><span class="ai-dot" style="background:{C['Open']}"></span>Open</span>
        <span><span class="ai-dot" style="background:{C['Closed']}"></span>Closed</span>
        <span><span class="ai-dot" style="background:{C['Unreleased']}"></span>Unreleased</span>
        <span><span class="ai-dot" style="background:{C['Unknown']}"></span>Unknown</span>
    </div>""",
    sizing_mode="stretch_width",
)

tabs = pn.Tabs(
    ("Q1 · Scaling", pn.bind(q1_scaling, filtered, w_highlight)),
    ("Q2 · Who leads", pn.Column(pn.bind(q2_heatmaps, filtered), pn.Row(w_bump_org), pn.bind(q2_bump, w_bump_org))),
    ("Q3 · Open vs closed", q3_open_closed()),
    ("Q4 · Compute vs quality", pn.bind(q4_compute_quality, w_access, w_highlight)),
    ("Model explorer", pn.bind(explorer, filtered)),
    ("Data & sources", sources_tab()),
    dynamic=True,
)

main = [pn.bind(tiles, filtered), tabs]
if META.get("is_sample"):
    main.insert(0, pn.pane.Alert(
        "**SYNTHETIC SAMPLE DATA** - invented numbers for testing only. "
        "Run `python scripts/fetch_data.py` then `python -m src.prepare` to load the real data.",
        alert_type="danger"))

template = pn.template.FastListTemplate(
    title="The AI Race · who builds the most powerful models, and does bigger mean better?",
    sidebar=[
        pn.pane.HTML('<div class="ai-sidebar-section">Quick story presets</div>'),
        w_preset_frontier, w_preset_open, w_preset_uschina,
        pn.layout.Divider(),
        pn.pane.HTML('<div class="ai-sidebar-section">Filters (Epoch-based views)</div>'),
        w_years,
        pn.pane.HTML('<div class="ai-sidebar-section">Access colour key</div>'),
        sidebar_legend,
        w_access,
        w_region, w_org, w_domain, w_frontier,
        pn.layout.Divider(),
        w_highlight, w_reset,
        pn.pane.Markdown(f"<small>Sources: Epoch AI · Arena. Prepared {META['prepared_on']}.</small>"),
    ],
    main=main,
    accent=config.ACCESS_COLORS["Open"],
    header_background="#b42318" if META.get("is_sample") else "#0f172a",
    sidebar_width=310,
)
template.servable()
