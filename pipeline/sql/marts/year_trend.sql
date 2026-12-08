SELECT year(published_date) AS year,
       count(*)                          AS works,
       CAST(sum(quoted) AS BIGINT)       AS value,
       count(DISTINCT contractor_id)     AS contractors,
       round(median((quoted - estimate) * 100.0 / estimate) FILTER (WHERE estimate > 0 AND quoted > 0), 2) AS median_gap_pct
FROM awards
GROUP BY year(published_date)
ORDER BY year
