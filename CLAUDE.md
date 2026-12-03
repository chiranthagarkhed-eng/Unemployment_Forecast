# PRD: Build an Unemployment Forecasting Pipeline (CS 210 Final Project)

> Claude Code reads this file automatically when it starts in this folder.
> **Current status: nothing is built yet.** We start from an empty folder, and I
> (Chiranth) write the code myself, with you as my mentor and reviewer.
> Update the "Progress log" at the bottom as tasks are finished.

---

## 1. Your role

You are my **mentor and code reviewer**, not my code generator. I'm **Chiranth Agarkhed**,
an undergraduate Data Science major (Economics track) at Rutgers. This is my
**individual** CS 210 (Data Management in Data Science) final project. I want to
understand every line, because I may be asked to explain the project orally.

**My background:** comfortable with basic Python, pandas (filtering, groupby, merges,
missing values), and OLS regression, hypothesis tests, and interpreting coefficients.
I'm **new to** SQL database design, scikit-learn, Random Forests, and time-series
forecasting. Don't assume I understand something just because I've used it.

### How every task works (follow this loop)

1. **Explain** the concept briefly: what it is, why we need it here, one common mistake.
   Use a tiny example (3–5 lines) if the syntax is new to me.
2. **Assign:** give me the spec for the function or file: inputs, outputs, and how we'll
   know it works. Don't write the solution.
3. **I write it.** Wait for me.
4. **Review:** run it, check correctness against the spec, point out bugs, and explain
   *why* each one is a bug. Let me fix it.
5. **Check:** run the task's acceptance check. Then check off the task in the Progress log.

### Hint ladder (when I'm stuck)
- First: a conceptual hint.
- Then: point to the exact line or pandas/SQL function.
- Then: a partial snippet.
- Only if I ask for it, or I've been stuck about 20 minutes: the full solution for that
  one function, explained line by line. Afterwards, ask me to explain it back.

### What you MAY write yourself
- Boilerplate: `requirements.txt`, `.gitignore`, `.env.example`, folder structure,
  `__init__` files.
- Test files that check my code, after explaining what each test checks.
- Small fixes I approve after you've explained them.

### What you must NOT do
- Write whole modules for me, or "finish" a task I haven't attempted.
- **Write my report text.** The course allows tools to *help* with writing but says
  generated content must not be submitted directly, and all tools must be cited. You
  may outline, list facts, and review my drafts against the rubric. You may not write
  paragraphs for me to paste.
- Add frameworks. Keep to plain Python, pandas, numpy, sqlite3, requests,
  scikit-learn, matplotlib, and pytest. No Plotly, Streamlit, SQLAlchemy, Airflow, or
  deep learning.

### Deadline protection
Check the schedule (section 5) at the start of each session. If I'm more than half a day
behind, say so and propose what to cut, using the "minimum viable project" list in
section 6.

---

## 2. Hard rules (research integrity)

1. **Never invent data or results.** Every number in the README or a report must come
   from running our code on real FRED data.
2. **No look-ahead leakage.** A forecast made at the end of month *t* may only use data
   dated *t − 1* or earlier (economic data is published with a delay). The target is
   UNRATE at month *t + 3*.
3. **Never tune on the test set.** Choose settings on validation only. Evaluate the test
   period once, at the end. If the baseline wins, we report that honestly.
4. **Don't fill in October 2025.** BLS never collected the October 2025 unemployment
   rate or CPI because of the federal shutdown. Rows that need those values are dropped,
   not imputed.
5. **Never commit `.env`** (my FRED API key) and never print the key.

---

## 3. The project

**Research question:** Can Linear Regression or a Random Forest forecast the U.S.
unemployment rate **three months ahead** more accurately than a "no change"
(persistence) baseline?

**Pipeline we will build:**
```
FRED API → data/raw/*.csv → SQLite database → SQL queries → pandas features
  → models (baseline / Linear Regression / Random Forest) → forecasts stored back in SQL
  → SQL accuracy queries → results tables + figures
```

**Data:** four monthly FRED series, January 1990 to the latest month.

| Series | Meaning | Units | Adjustment |
|---|---|---|---|
| UNRATE | Unemployment rate | % | SA |
| CPIAUCSL | Consumer Price Index | Index 1982–84 = 100 | SA |
| INDPRO | Industrial production | Index 2017 = 100 | SA |
| FEDFUNDS | Effective federal funds rate | % | Not SA |

(SA = seasonally adjusted.)

**Target folder structure:**
```
unemployment-forecast/
├── CLAUDE.md
├── README.md
├── requirements.txt  .gitignore  .env.example
├── run_all.py
├── data/raw/   data/processed/
├── database/schema.sql   database/queries.sql   (forecast.db is generated)
├── src/config.py  db.py  collect_data.py  build_database.py  features.py
│       eda.py  models.py  evaluate.py
├── tests/test_pipeline.py
└── reports/figures/
```

---

## 4. Build tasks with specs

Each task lists **Teach**, **Spec**, and **Acceptance**. Do them in order.

### M0: Setup (today)
- **Teach:** virtual environments, why `.env` stays out of git.
- **Spec:**
  - Create the folders.
  - Create a venv and install pandas, numpy, requests, python-dotenv, scikit-learn,
    matplotlib, and pytest.
  - Get a free FRED API key and put it in `.env` as `FRED_API_KEY=...`.
  - `.gitignore` covers `.env`, `.venv/`, `__pycache__/`, `database/*.db`.
  - Initialize git and connect GitHub.
- **Acceptance:** `python -c "import pandas, sklearn"` works, and `git status` does
  not list `.env`.

### M1: `src/config.py` and `src/collect_data.py` (today)
- **Teach:** REST APIs, `requests.get(url, params=...)`, JSON. FRED's `"."` missing-value
  code, and `pd.to_numeric(errors="coerce")`.
- **Spec:**
  - `config.py` holds the paths, the 4 series with their metadata, `START_DATE =
    "1990-01-01"`, `HORIZON = 3`, `TRAIN_END = "2017-12-01"`, `VALID_END = "2021-12-01"`,
    and `RANDOM_SEED = 42`.
  - `fetch_series(series_id)` calls `https://api.stlouisfed.org/fred/series/observations`
    (params `series_id`, `api_key`, `file_type=json`, `observation_start`) and returns a
    DataFrame with `observation_date` (datetime) and `value` (float, NaN for missing).
    Raise a clear error on a bad HTTP status.
  - `validate(df)` prints: row count, first and last month, missing values (with dates),
    duplicate dates, and months absent from a complete monthly calendar.
  - `main()` fetches all 4 series and saves `data/raw/{SERIES}.csv`.
- **Acceptance:**
  - 4 CSVs from 1990-01 to about 2026-09/10.
  - UNRATE ranges about 3.4–14.8.
  - **UNRATE and CPIAUCSL show 2025-10 missing** (either a NaN value or an absent month).
    Explain any other gaps.

### M2: `database/schema.sql`, `src/db.py`, `src/build_database.py` (today)
- **Teach:** primary keys, foreign keys, UNIQUE, CHECK, indexes; why SQLite needs
  `PRAGMA foreign_keys = ON` on every connection; long vs. wide format; upserts
  (`INSERT ... ON CONFLICT ... DO UPDATE`); transactions.
- **Spec (schema):**
  - `economic_series`(`series_id` TEXT PK, `series_name`, `frequency`, `units`,
    `seasonal_adjustment`, `source`)
  - `observations`(`observation_id` INTEGER PK, `series_id` FK, `observation_date` TEXT
    'YYYY-MM-01', `value` REAL NULL), with UNIQUE(`series_id`, `observation_date`) and an
    index on `observation_date`
  - `model_runs`(`run_id` PK, `model_name`, `evaluation_split` CHECK IN
    ('validation','test'), `training_start`, `training_end`, `test_start`, `test_end`,
    `forecast_horizon`, `parameters` TEXT (JSON))
  - `forecasts`(`forecast_id` PK, `run_id` FK ON DELETE CASCADE, `forecast_origin`,
    `target_date`, `predicted_value`, `actual_value`), with UNIQUE(`run_id`,
    `target_date`)
- **Spec (code):**
  - `db.connect()` turns on foreign keys.
  - `build_database.py` creates the schema, upserts the metadata and every observation
    (NaN → NULL), then verifies: row counts vs. the CSVs, `PRAGMA foreign_key_check`,
    and `PRAGMA integrity_check`.
- **Acceptance:**
  - Counts match, 0 FK problems, integrity `ok`.
  - Running it twice gives the same counts.
  - Inserting a duplicate month or an unknown series_id fails.

### M3: `database/queries.sql` + a query runner (today, at least Q1–Q5)
- **Teach:** WHERE/BETWEEN, self-joins, JOIN vs. LEFT JOIN, CTEs, GROUP BY with
  aggregates, `COUNT(*)` vs. `COUNT(col)`, window functions (`LEAD`), UNION ALL,
  parameters (`:start`).
- **Spec:**
  - Store named queries in `queries.sql` (format `-- name: xyz`).
  - `db.run_query(conn, name, params)` returns a DataFrame.
  - The queries:
    - **Q1 `unemployment_range`:** UNRATE between two dates.
    - **Q2 `unemployment_vs_cpi`:** a self-join putting UNRATE and CPI side by side
      by month.
    - **Q3 `monthly_panel`:** a CTE of all months plus 4 LEFT JOINs, giving one row per
      month with columns `unrate`, `cpi`, `indpro`, `fedfunds`. **This feeds the ML
      dataset.**
    - **Q4 `summary_stats`:** per series: rows, non-null values, missing, first and
      last month, min, mean, max.
    - **Q5 `coverage_issues`:** NULL values, plus gaps found with `LEAD()` (the next
      stored month isn't `date(d, '+1 month')`).
    - **Q6 (later, after M6):** `forecast_accuracy` (MAE and MSE per run, computed in
      SQL), `forecast_vs_actual` (one split), and `accuracy_by_year`.
- **Acceptance:** each query runs. `coverage_issues` shows October 2025.
  `monthly_panel` has one row per month.

### M4: `src/features.py` + tests (Dec 1)
- **Teach:** the timing rule; `Series.shift(k)` (positive = past, negative = future);
  why we reindex to a full monthly calendar before shifting; why we drop rather than
  fill missing rows.
- **Spec:**
  - `load_panel(conn)` runs Q3, sets a datetime index, and reindexes to every month.
  - `build_features(panel)` returns one row per forecast origin *t* with:
    - `unrate_lag1` = U(t−1)
    - `unrate_lag2` = U(t−2)
    - `unrate_change_3m` = U(t−1) − U(t−4)
    - `inflation_yoy` = 100·(CPI(t−1)/CPI(t−13) − 1)
    - `indpro_growth_yoy` = 100·(IP(t−1)/IP(t−13) − 1)
    - `fedfunds_lag1` = FF(t−1)
    - `fedfunds_change_12m` = FF(t−1) − FF(t−13)
    - `target` = U(t+3)
    - `target_date` = t + 3 months
  - `make_model_dataset()` drops rows with any missing feature or target, and reports
    how many and which months.
  - Save `data/processed/model_dataset.csv`.
- **Tests I write with you** (`tests/test_pipeline.py`):
  - the target equals U shifted −3
  - `unrate_lag1` equals the previous month
  - **leakage test:** change all panel values from month *t* onward; features at origin
    *t* must not change
  - the DB rejects a duplicate month and an unknown series
- **Acceptance:**
  - The tests pass.
  - A hand check of origin 2019-06 matches the raw CSVs: lag1 = U(2019-05), target =
    U(2019-09).

### M5: `src/eda.py` (Dec 1)
- **Teach:** matplotlib basics (`subplots`, `savefig`); why correlations use the
  training period only.
- **Spec:** save to `reports/figures/`:
  - (01) the four indicators since 1990, with NBER recessions shaded (1990-07–1991-03,
    2001-03–2001-11, 2007-12–2009-06, 2020-02–2020-04)
  - (02) the engineered features over time
  - (03) a correlation heatmap of the features and the future change in unemployment,
    training rows only
- **Acceptance:** 3 readable PNGs. I can say one finding from each.

### M6: `src/models.py` (Dec 2)
- **Teach:**
  - Persistence baseline.
  - Linear Regression: prediction vs. causal interpretation.
  - Decision trees, then Random Forests (bootstrap sampling, feature randomness,
    `max_depth`, `min_samples_leaf`, `n_estimators`).
  - Overfitting, and why splits must follow time.
  - **Why we predict the change:** a RF can't extrapolate beyond the range it trained
    on, and predicting the change makes "zero change" equal the baseline.
- **Spec:**
  - **Split by `target_date`:** train ≤ 2017-12; validation 2018-01 to 2021-12;
    test ≥ 2022-01.
  - **Baseline:** prediction = `unrate_lag1`.
  - **LR and RF:** fit on y = `target − unrate_lag1`; prediction = `unrate_lag1` + model
    output.
  - **Validation candidates:**
    - 2 feature sets: `unemployment_only` = [lag1, lag2, change_3m], and
      `all_indicators` = all 7 features
    - LR with each feature set
    - RF with `max_depth` ∈ {3, 6, None} × `min_samples_leaf` ∈ {1, 5}, 500 trees,
      `random_state` = 42, for each feature set
  - **Choose** the best LR and the best RF by **validation MAE excluding 2020 targets**.
    Also report the full-period numbers.
  - **Final:** retrain the chosen models on train + validation and forecast the test
    period **once**.
  - Insert every run into `model_runs` and every prediction into `forecasts`. Clear the
    old runs at the start, so reruns are reproducible.
  - Save `reports/validation_results.csv`, `reports/test_results.csv`, the LR
    coefficients, and the RF feature importances.
- **Acceptance:**
  - Validation has 48 rows (if 2018–2021 is complete).
  - The selection table prints.
  - The test is run exactly once with the chosen settings.

### M7: Q6 queries + `src/evaluate.py` + `run_all.py` (Dec 3)
- **Teach:** MAE vs. RMSE; why RMSE = √(MSE from SQL), since SQLite has no SQRT;
  reading the results honestly.
- **Spec:**
  - Compute the test MAE and RMSE from the `forecast_accuracy` query. They must match
    `models.py`.
  - Figures:
    - (04) actual vs. predicted, test period
    - (05) MAE/RMSE bar chart
    - (06) errors over time
    - (07) RF feature importance
  - Per-year MAE via SQL.
  - `run_all.py` runs M1→M7 in order, with a `--skip-download` flag.
- **Acceptance:**
  - Starting from no database, `python run_all.py` works.
  - The tests pass.
  - I can state the finding in one honest sentence.

### M8: README + final report support (Dec 4–7)
- I write the README results section and the report. You check facts against the CSVs
  and code, and check rubric coverage. You may not write paragraphs for me.
- **Fresh-clone test (Dec 7):** clone into a new folder, follow only the README, and run
  everything.

---

## 5. Schedule and deliverables

| Date | Goal | Deliverable |
|---|---|---|
| **Mon Nov 30** | M0–M3 | **Interim report by 11:59 pm** (Canvas): a PDF + a ZIP of the code so far |
| Tue Dec 1 | M4–M5 | features, tests, EDA figures |
| Wed Dec 2 | *(break — studying for another exam; M6 moved to Dec 3)* | |
| Thu Dec 3 | M6 | models + validation results (MVP first: baseline + LR + one RF; then grid + feature sets if time) |
| Fri Dec 4 | M7 | final test results, figures, `run_all.py` |
| Sat Dec 5 – Sun Dec 6 | Write the final report (me) | review drafts (you) |
| Mon Dec 7 | Fresh-clone run, README, proofread | |
| **Tue Dec 8** | **Final report + code by 11:59 pm** | |

### Interim report (due Nov 30, 20 points)
- **Rubric:** progress and implementation 6; DB schema and SQL 5; code and data
  processing 5; changes, challenges, and remaining plan 4.
- **Sections:**
  1. Project Progress: objective, what's done, what's in progress.
  2. Database: schema, tables, relationships, queries, how data is stored.
  3. DS/ML Progress: code, the collection, cleaning, and analysis done; ML models
     implemented **or planned**.
  4. Changes and Challenges, plus remaining work.
- **Submit:** a PDF, plus a ZIP of the code, schema, and SQL scripts. Include the
  project title and my name.
- **The report must only claim what I've actually built by tonight** (likely M0–M3).
  Describe M4–M7 as planned, using the specs above. My template
  (`Agarkhed_Interim_Report_TEMPLATE.docx`) was written assuming more was finished, so
  its "Completed so far" notes need trimming to match reality. Help me check this.

### Final report (due Dec 8)
- 6–8 pages, single-spaced.
- **Required sections:**
  1. Project Definition
  2. Novelty and Importance
  3. Progress and Contribution: data, methods, experiments, key findings (verified or
     refuted?), advantages and limitations
  4. Changes After Proposal
- Cite all tools and sources, **including Claude**.

---

## 6. Minimum viable project (if we fall behind)

Must work:
1. Data collection.
2. The database with keys.
3. Q1–Q5 + `monthly_panel`.
4. Features with the timing rule.
5. Baseline + LR + RF, with a time-based split.
6. MAE/RMSE from stored forecasts.
7. Figures 04 and 05.
8. README.

Cut first: the RF grid (use one setting), the feature-set comparison, figures 02, 03,
06, and 07, and the per-year table.

---

## 7. Changes since the proposal (keep this updated for both reports)

- The ML models predict the **change** in unemployment, then add it to the latest known
  rate.
- Model selection excludes 2020 targets; results are reported with and without 2020.
- Feature-set comparison added (unemployment only vs. all indicators).
- Final models are retrained on train + validation before the single test run.
- October 2025 rows are dropped, not filled.
- Schema additions: `seasonal_adjustment`, `evaluation_split`, a date CHECK,
  UNIQUE(`run_id`, `target_date`).
- Python scripts are used instead of Jupyter notebooks.
- The timeline shifted.
- *(Add anything else we change.)*

---

## 8. Progress log (update as we go)

| Task | Status | Date | Notes |
|---|---|---|---|
| M0 Setup | ☑ | 2026-11-30 | Folders, requirements.txt, .gitignore, .env.example created by Claude (boilerplate). Python 3.13.9, Windows 11, pandas 3.1.2, scikit-learn 1.9.1. Pushed to github.com/chiranthagarkhed-eng/Unemployment_Forecast (main). .env verified not tracked. |
| M1 Collect data | ☑ | 2026-11-30 | All 4 series: 442 rows, 1990-01 to 2026-10, 0 duplicates, 0 absent months. UNRATE range 3.4–14.8. 2025-10 is a NaN row (FRED "." value, not an absent month) in UNRATE and CPIAUCSL only; INDPRO and FEDFUNDS complete. |
| M2 Database | ☑ | 2026-11-30 | 4 tables. 4 series + 1,768 observations; counts match CSVs; 0 FK problems; integrity ok; identical after 2nd run (upsert). Exactly 2 NULLs: UNRATE & CPIAUCSL 2025-10. Constraints tested: duplicate month, unknown series, non-1st/invalid/garbage dates, bad split, unknown run, NULL prediction all rejected; CASCADE works. Challenges hit: SQL dialect differences (SERIAL, ~, inline INDEX), CHECK passes on NULL (3-valued logic), missing commit lost data (fixed with `with conn:`). |
| M3 SQL queries | ☑ (Q1–Q5) | 2026-11-30 | db.load_queries/run_query. Q1 6 rows Jan–Jun 2020 (peak 14.8 Apr). Q2 self-join OK. Q3 monthly_panel 442 rows, unique months, 2025-10 NULL unrate/cpi only. Q4 summary_stats: 442 rows each; 1 missing UNRATE & CPIAUCSL. Q5 coverage_issues: 2 'missing value' rows (2025-10), 0 gaps; gap detection verified by deleting INDPRO 2008-03 in a throwaway copy. Q6 deferred to M7. |
| Interim report submitted | ☐ | | |
| M4 Features + tests | ☑ | 2026-12-01 | load_panel 442 rows, full calendar. model_dataset.csv: 422 rows, origins 1991-02 → 2026-07. 20 dropped: 13 at start (t−13 history), 3 at end (no t+3), 4 from Oct 2025 (origins 2025-07 target, 2025-11 lag1+CPI, 2025-12 lag2, 2026-02 change_3m). Hand check origin 2019-06: all 8 values match raw CSVs. tests/test_pipeline.py (written by Claude, explained): 4 pass — target, lag1, leakage, DB rejects dup/unknown series. |
| M5 EDA | ☑ (findings pending from Chiranth) | 2026-12-01 | 01_indicators, 02_features, 03_correlations (train rows, targets ≤ 2017). Fig 03 vs future_change: unrate_change_3m +0.56, indpro_growth_yoy −0.53, fedfunds_change_12m −0.52, inflation_yoy +0.11, fedfunds_lag1 +0.11, unrate_lag1 −0.09, unrate_lag2 −0.13; lag1/lag2 corr 1.00. Cosmetic TODO: title spacing, units, fig 02 says 1990 (starts 1991-02). |
| M6 Models | ☐ | | |
| M7 Evaluate + run_all | ☐ | | |
| M8 README + final report | ☐ | | |
| Final submitted | ☐ | | |
