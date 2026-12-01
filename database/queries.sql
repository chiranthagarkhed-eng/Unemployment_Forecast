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

