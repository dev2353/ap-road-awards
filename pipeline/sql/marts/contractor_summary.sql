SELECT contractor_id, contractor_name,
       count(*)                      AS works,
       CAST(sum(quoted) AS BIGINT)   AS value,
       count(DISTINCT district_id)   AS districts,
       min(published_date)           AS first_published,
       max(published_date)           AS last_published,
       round(median((quoted - estimate) * 100.0 / estimate) FILTER (WHERE estimate > 0 AND quoted > 0), 2) AS median_gap_pct
FROM awards
JOIN dim_contractor USING (contractor_id)
GROUP BY contractor_id, contractor_name
ORDER BY value DESC, contractor_id
