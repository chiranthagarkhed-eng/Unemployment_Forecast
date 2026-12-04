-- name: unemployment_range

SELECT observation_date, value FROM observations
WHERE series_id = 'UNRATE' AND observation_date BETWEEN :start AND :end
ORDER BY observation_date;


-- name: unemployment_vs_cpi
SELECT u.observation_date, u.value AS unrate, c.value as cpi
FROM observations u
JOIN observations c ON u.observation_date = c.observation_date
WHERE u.series_id = 'UNRATE' AND c.series_id = 'CPIAUCSL'
AND u.observation_date BETWEEN :start AND :end
ORDER BY u.observation_date;


-- name: monthly_panel
WITH months AS (
    SELECT DISTINCT observation_date
    FROM observations
)

SELECT m.observation_date, u.value AS unrate, c.value AS cpi, i.value as indpro, f.value as fedfunds
FROM months m
LEFT JOIN observations u 
    ON m.observation_date = u.observation_date AND u.series_id = 'UNRATE'
LEFT JOIN observations c 
    ON m.observation_date = c.observation_date AND c.series_id = 'CPIAUCSL'
LEFT JOIN observations i
    ON m.observation_date = i.observation_date AND i.series_id = 'INDPRO'
LEFT JOIN observations f
    ON m.observation_date = f.observation_date AND f.series_id = 'FEDFUNDS'
ORDER BY m.observation_date;

-- name: summary_stats
SELECT series_id, COUNT(*) AS n_rows, 
    COUNT(value) AS n_values, COUNT(*) - COUNT(value) AS n_missing, 
    MIN(observation_date) AS first_month, MAX(observation_date) AS last_month, 
    MIN(value) AS min_value, ROUND(AVG(value),2) AS mean_value, 
    MAX(value) AS max_value FROM observations
GROUP BY series_id
ORDER BY series_id;

-- name: coverage_issues

SELECT series_id, observation_date, 'missing value' AS issue
FROM observations
WHERE value IS NULL

UNION ALL

SELECT series_id, observation_date, 'gap after this month' as issue
FROM (
    SELECT series_id, observation_date,
        LEAD(observation_date) OVER (PARTITION BY series_id ORDER BY observation_date) AS next_date
    FROM observations
)

WHERE next_date IS NOT NULL
    AND next_date <> date(observation_date, '+1 month')
ORDER BY series_id, observation_date;

-- name: forecast_accuracy

SELECT r.run_id, r.model_name, r.evaluation_split, r.parameters, 
       COUNT(*) as n, 
       AVG(ABS(f.actual_value - f.predicted_value)) as mae, 
       AVG((f.actual_value - f.predicted_value) * (f.actual_value - f.predicted_value)) as mse
       FROM model_runs AS r
       JOIN forecasts AS f ON r.run_id = f.run_id
       GROUP BY r.run_id
       ORDER BY r.evaluation_split, mae;


-- name: forecast_vs_actual

SELECT r.model_name, f.forecast_origin, f.target_date, f.predicted_value, f.actual_value, 
       f.predicted_value - f.actual_value AS error
FROM model_runs AS r
JOIN forecasts AS f on r.run_id = f.run_id
WHERE r.evaluation_split = :split
ORDER BY r.model_name, f.target_date;


-- name: accuracy_by_year
SELECT r.model_name, strftime('%Y', f.target_date) AS year, 
       COUNT(*) as n, 
       AVG(ABS(f.actual_value - f.predicted_value)) as mae, 
       AVG((f.actual_value - f.predicted_value) * (f.actual_value - f.predicted_value)) as mse
FROM model_runs AS r
JOIN forecasts AS f on r.run_id = f.run_id
WHERE r.evaluation_split = :split
GROUP BY r.model_name, year
ORDER BY year, r.model_name;
