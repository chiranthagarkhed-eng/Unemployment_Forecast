CREATE TABLE IF NOT EXISTS economic_series(
    series_id TEXT PRIMARY KEY,
    series_name TEXT,
    frequency TEXT,
    units TEXT,
    seasonal_adjustment TEXT,
    source TEXT
);

CREATE TABLE IF NOT EXISTS observations(
    observation_id INTEGER PRIMARY KEY,
    series_id TEXT NOT NULL REFERENCES economic_series(series_id),
    observation_date TEXT NOT NULL CHECK (date(observation_date) IS NOT NULL AND observation_date = date(observation_date) AND strftime('%d', observation_date) = '01'),
    value REAL,
    UNIQUE(series_id, observation_date)
);

CREATE INDEX IF NOT EXISTS idx_obs_date ON observations(observation_date);

CREATE TABLE IF NOT EXISTS model_runs(
    run_id INTEGER PRIMARY KEY,
    model_name TEXT NOT NULL,
    evaluation_split TEXT NOT NULL CHECK(evaluation_split IN ('validation', 'test')),
    training_start TEXT,
    training_end TEXT,
    test_start TEXT,
    test_end TEXT,
    forecast_horizon INTEGER,
    parameters TEXT
);

CREATE TABLE IF NOT EXISTS forecasts(
    forecast_id INTEGER PRIMARY KEY,
    run_id INTEGER NOT NULL REFERENCES model_runs(run_id) ON DELETE CASCADE,
    forecast_origin TEXT NOT NULL,
    target_date TEXT NOT NULL,
    predicted_value REAL NOT NULL,
    actual_value REAL,
    UNIQUE(run_id, target_date)
);