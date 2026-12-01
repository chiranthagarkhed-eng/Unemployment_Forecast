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

