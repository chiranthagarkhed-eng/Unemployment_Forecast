# Unemployment Forecast

**Research question:** Can machine learning models (Linear Regression and Random Forest), using
macroeconomic indicators, predict the U.S. unemployment rate three months ahead more accurately
than a simple no-change baseline?

CS 210 – Data Management for Data Science (Fall 2026) · Chiranth Agarkhed

The project is an end-to-end pipeline: it downloads four monthly indicators from FRED, stores
them in a SQLite database, uses SQL to build the modeling dataset, trains and compares three
forecasting models, writes every forecast back into the database, and evaluates them with SQL.

```
FRED API → data/raw (CSV) → SQLite database → SQL queries → pandas features
        → models (baseline / Linear Regression / Random Forest) → forecasts stored in SQL
        → SQL accuracy queries → reports (tables + figures)
```

## Project structure

| Folder / file | What's in it |
|---|---|
| `src/` | Python code for each step: collect data → build database → features → EDA → models → evaluate |
| `database/` | `schema.sql` (tables), `queries.sql` (all SQL queries), `forecast.db` (the database) |
| `data/` | `raw/` FRED downloads and `processed/` modeling dataset |
| `reports/` | result tables (CSV) and `figures/` |
| `tests/` | pipeline tests |
| `run_all.py` | runs the whole pipeline |
| `requirements.txt`, `.env.example` | setup files |

## Setup

Requires Python 3.10 or newer.

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate

pip install -r requirements.txt
```

## How to run

**Option A – reproduce the results with the included data (no API key needed):**

```bash
python run_all.py --skip-download
```

This uses the CSVs already in `data/raw/` (January 1990 – October 2026) and rebuilds the
database, features, models, results, and figures.

**Option B – download fresh data from FRED:**

1. Get a free API key at https://fred.stlouisfed.org/docs/api/api_key.html
2. Copy `.env.example` to a new file named `.env` and paste your key:
   `FRED_API_KEY=your_key_here`
3. Run:

```bash
python run_all.py
```

Newly published or revised FRED data may change the results slightly.
To start completely fresh, delete `database/forecast.db` before running.

## Running the tests

```bash
python -m pytest tests/
```

The tests check that the target is the unemployment rate three months ahead, that features never
use future data (look-ahead leakage), and that the database rejects duplicate months and unknown
series.

## Outputs

| File | Contents |
|---|---|
| `reports/validation_results.csv` | validation MAE for every model and setting (2018–2021) |
| `reports/test_results.csv` | final test MAE for the three chosen models (2022–2026) |
| `reports/accuracy_table.csv`, `reports/accuracy_by_year.csv` | MAE / RMSE computed with SQL |
| `reports/lr_coefficients.csv`, `reports/rf_feature_importance.csv` | what the models learned |
| `reports/figures/01–07_*.png` | indicator, correlation, forecast, and error figures |

## Results

Test period 2022–2026 (54 forecasts), errors in percentage points:

| Model | MAE | RMSE |
|---|---|---|
| **No-change baseline** | **0.156** | **0.210** |
| Linear Regression | 0.528 | 0.662 |
| Random Forest | 1.142 | 1.854 |

Both models beat the baseline on the validation period (2018–2021, excluding 2020), but the
baseline was the most accurate on the test period, so the hypothesis was not supported. See the
final report for the full discussion.

## Data notes

- Source: Federal Reserve Bank of St. Louis, FRED – series UNRATE, CPIAUCSL, INDPRO, FEDFUNDS
  (monthly, from January 1990).
- The October 2025 unemployment rate and CPI were never collected because of the federal
  government shutdown. They are stored as NULL, and the forecast rows that depend on them are
  dropped, not filled in.
- A forecast made at the end of month *t* uses only data up to month *t − 1* (economic data is
  published with a delay) and predicts the unemployment rate in month *t + 3*.
- The data split is chronological by the month being predicted: train ≤ 2017, validation
  2018–2021, test 2022 onward.
