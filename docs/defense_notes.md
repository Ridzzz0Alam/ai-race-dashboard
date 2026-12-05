# Defense notes

Draft structure for a ~10 minute presentation. **Replace every _[fill in]_ with numbers from the real data,
in your own words.** Nothing here is a result yet — the project was built and tested on synthetic data.

## 1. Opening (30 s)

"AI models are growing faster than almost any technology. I combined Epoch AI's database of notable AI models
with almost three years of Arena leaderboard history to ask four questions: how fast is AI scaling, who leads,
are open models catching up, and does bigger actually mean better?"

## 2. Datasets (1 min)

- **Epoch AI — Notable AI Models:** _[n]_ models from _[first date]_ to _[last date]_; one row per model with release date,
  organisation, country, parameters, training compute (FLOP), estimated cost, accessibility. CC BY. Downloaded _[date]_.
- **Arena leaderboard dataset (Hugging Face):** every published leaderboard since May 2023; rating, confidence interval,
  votes and licence per model. CC BY 4.0. Last leaderboard in my download: _[date]_.
- Why two sources: Epoch tells me how *big* a model is; Arena tells me how *good* people think it is. Q4 needs both.

## 3. Data preparation (2 min) — open the "Data & sources" tab

1. Type conversion: dates; compute and parameters arrive as text in scientific notation.
2. Removed: _[n]_ duplicate names, _[n]_ rows without a valid date (show the log table).
3. Impossible values (≤ 0) → missing.
4. **Missing compute is kept, not imputed:** _[x]_% of models have no estimate, mostly closed models. Imputing would invent numbers for exactly the most secretive labs — I show it as a KPI instead.
5. Derived variables: year, region (from a lookup table I built), open/closed, log compute.
6. Arena: _1.3 M_ rows → one category → last snapshot per month → _[n]_ rows.
7. **Joining the sources** — the hardest step: normalisation + manual table + strict fuzzy rule; _[n]_ matched, _[n]_ by hand. Version numbers must agree exactly, so GPT-4 never matches GPT-4o.

## 4. Design decisions (1.5 min)

- **One colour = one meaning**: blue = open weights, orange = closed, everywhere; grey for context.
- **Log scales** for compute and parameters: values span over 10 orders of magnitude; on a linear axis everything before 2020 is a flat line at zero.
- **Scatter + trend line** for Q1 rather than a line chart: each model is an individual event, not a time series.
- **Heatmaps** for region × year: two categorical dimensions and a count — a grouped bar chart with 15 years × 5 regions would be unreadable.
- **Bump chart** for leadership: rank matters more than rating; grey context + one highlighted organisation.
- **Shaded gap** in Q3: the question is about the *distance* between the lines.
- **Confidence whiskers** in Q4: Arena ratings are estimates; overlapping whiskers mean "not really different".
- **Linked views**: brushing in Q1 selects the same models in both scatters and fills the table; clicking a row in the explorer highlights that model in Q1 and Q4.

## 5. Live demo script (3 min)

1. Q1: point at the trend label (_[x]_ months doubling). Tick *Frontier only* → doubling time changes to _[y]_.
2. Box-select the newest cluster → table shows which models; hover one.
3. Q2: region heatmap → _[insight]_. Bump chart: switch highlight to _[org]_.
4. Q3: gap from _[a]_ to _[b]_ points.
5. Q4: r = _[r]_; highlight _[model]_ that sits far above/below the trend.
6. Explorer: search an organisation in the header filter, click a row → highlighted in Q1.

## 6. Key insights (fill in after Phase 4)

- **Q1:** _[fill in]_
- **Q2:** _[fill in]_
- **Q3:** _[fill in]_
- **Q4:** _[fill in]_

## 7. Limitations (30 s)

Compute figures are estimates; missing values are not random; Arena measures preference and ratings drift; matching is imperfect; Q4 has a small n.

## Likely examiner questions

- *Why not impute missing compute?* — see 3.4.
- *Isn't the trend line machine learning?* — No: an ordinary least-squares line on log scale, like a spreadsheet trendline; it summarises, it doesn't predict.
- *Why is Q4 so small?* — Only models in both sources with a disclosed compute can be plotted; closed labs rarely disclose.
- *How do you know the matching is right?* — exact rules + manual review of every fuzzy match; the full table is in the app.
- *Why these chart types?* — section 4.

## Decisions log

(Agents append one line per decision here.)
- 2026-12-05: Checked all 11 fuzzy name matches by hand; 9 were different models (vision "V/VL" variants, Flash-Lite vs Flash Image, non-thinking vs thinking) and were excluded via the manual table. The two "-max" matches are the same model at a higher reasoning setting, so they were kept.
- 2026-12-05: Kept Canada, South Korea and Japan in the "Other" region (as the lookup table already did): each has too few notable models (29, 23, 9) for its own heatmap row.
- 2026-12-05: Arena organisation names are lower-cased during cleaning, because Arena spells some organisations two ways (e.g. "Bytedance" / "bytedance"), which would split one organisation into two lines. Empty names become "unknown".
- 2026-12-05: The leadership bump chart shows only ranks 1–8. In 2023 there were few organisations, so 40 of them were "ever top 8" and later dropped to rank 56: drawing every rank made the chart unreadable.
- 2026-12-05: Found that the Arena dataset's May–Nov 2023 leaderboards contain no GPT-4 or Claude (PaLM-2 is the only closed model), so Q3's early "open ahead" months are a coverage gap, not a real result. Decision on how to show this is still open.
- 2026-12-05: Q3 and the leadership chart start in Dec 2023 (setting ARENA_COMPARISON_START). The raw Arena file has no GPT-4 or Claude before 2023-12-06, so earlier months would wrongly show open models ahead. Q4 still uses all months.
- 2026-12-05: Added 9 hand-checked model pairs (16 Arena names) to the manual match table: 3 fix wrong automatic matches (e.g. gpt-4-0613 is the June 2023 GPT-4, not March), 6 add models (Llama 4 Scout/Maverick, Mixtral 8x7B, Nova Pro, Nemotron 3 Nano/Ultra). Each was checked against Epoch's release date or parameter count. Skipped Olmo 3 32B Think and Kimi K2 Thinking Turbo: it is not certain they are the same model Epoch measured. Q4 went from 56 to 64 models; r stayed about 0.42.
- 2026-12-05: Q4's x-axis no longer shares its range with Q1's compute axis (both use the same column, and Panel links them by default), so Q4 now zooms to its own data.
