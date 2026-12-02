"""Tests for the unemployment forecasting pipeline.


The feature tests use a small FAKE panel (made-up numbers), not real FRED data,
so they are fast, need no internet or database, and have answers we know in advance.
"""
import sqlite3
import sys
from pathlib import Path

import pandas as pd
import pytest

# Our modules live in src/ and import each other as "from config import ...",
# so src/ must be on Python's search path before we import them.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import db  # noqa: E402
from config import HORIZON  # noqa: E402
from features import build_features  # noqa: E402

FEATURE_COLS = [
    "unrate_lag1", "unrate_lag2", "unrate_change_3m", "inflation_yoy",
    "indpro_growth_yoy", "fedfunds_lag1", "fedfunds_change_12m",
]


def make_fake_panel(n_months=30):
    """A panel shaped exactly like load_panel()'s output, with simple, distinct values."""
    dates = pd.date_range("2000-01-01", periods=n_months, freq="MS")
    i = pd.Series(range(n_months), index=dates, dtype=float)
    return pd.DataFrame({
        "unrate": 4.0 + 0.1 * i,      # 4.0, 4.1, 4.2, ...  (every month different)
        "cpi": 100.0 + i,
        "indpro": 50.0 + 0.5 * i,
        "fedfunds": 1.0 + 0.05 * i,
    })


def test_target_is_unrate_3_months_ahead():
    panel = make_fake_panel()
    features = build_features(panel)
    for origin in features.index:
        target_month = origin + pd.DateOffset(months=HORIZON)
        if target_month in panel.index:
            assert features.loc[origin, "target"] == panel.loc[target_month, "unrate"]
            assert features.loc[origin, "target_date"] == target_month
        else:
            # Past the end of the data, the target must be missing (not invented).
            assert pd.isna(features.loc[origin, "target"])


def test_lag1_is_previous_month():
    panel = make_fake_panel()
    features = build_features(panel)
    for origin in features.index[1:]:
        previous_month = origin - pd.DateOffset(months=1)
        assert features.loc[origin, "unrate_lag1"] == panel.loc[previous_month, "unrate"]


def test_no_future_leakage():
    """Changing data from month t onward must not change any feature at origins <= t.

    If it did, some feature secretly uses data dated t or later (look-ahead leakage).
    """
    panel = make_fake_panel()
    t = panel.index[20]

    tampered = panel.copy()
    tampered.loc[t:, :] = 999.0          # wreck every value from month t onward

    original = build_features(panel)
    after = build_features(tampered)

    # Features at every origin up to and including t must be identical.
    pd.testing.assert_frame_equal(original.loc[:t, FEATURE_COLS], after.loc[:t, FEATURE_COLS])

    # Sanity check that the tampering really happened: the target (which is
    # SUPPOSED to look ahead) should change at origin t.
    assert original.loc[t, "target"] != after.loc[t, "target"]


def test_db_rejects_bad_rows():
    conn = db.connect(":memory:")       # throwaway database, never touches forecast.db
    db.create_schema(conn)
    conn.execute(
        "INSERT INTO economic_series VALUES ('UNRATE', 'Unemployment Rate', 'Monthly', 'Percent', 'SA', 'FRED')"
    )
    conn.execute(
        "INSERT INTO observations (series_id, observation_date, value) VALUES ('UNRATE', '2020-01-01', 3.6)"
    )

    # Same series + same month twice -> UNIQUE(series_id, observation_date) must reject it.
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO observations (series_id, observation_date, value) VALUES ('UNRATE', '2020-01-01', 9.9)"
        )

    # A series that isn't in economic_series -> the FOREIGN KEY must reject it.
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO observations (series_id, observation_date, value) VALUES ('FAKE', '2020-02-01', 1.0)"
        )
    conn.close()
