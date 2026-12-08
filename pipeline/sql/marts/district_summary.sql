-- Per district: volume, value and the contractor with the highest awarded value.
WITH by_contractor AS (
    SELECT district_id, contractor_id, count(*) AS works, sum(quoted) AS value
    FROM awards
    WHERE district_id IS NOT NULL
    GROUP BY district_id, contractor_id
),
top AS (
    SELECT * FROM by_contractor
    QUALIFY row_number() OVER (PARTITION BY district_id ORDER BY value DESC, contractor_id) = 1
),
totals AS (
    SELECT district_id,
           count(*)                                   AS works,
           CAST(sum(quoted) AS BIGINT)                AS value,
           count(DISTINCT contractor_id)              AS contractors,
           median(quoted) FILTER (WHERE quoted > 0)   AS median_work_value
    FROM awards
    WHERE district_id IS NOT NULL
    GROUP BY district_id
)
SELECT d.district_name, t.*,
       c.contractor_name                             AS top_contractor,
       top.works                                     AS top_contractor_works,
       CAST(top.value AS BIGINT)                     AS top_contractor_value,
       round(top.value * 100.0 / nullif(t.value, 0), 1) AS top_contractor_share_pct
FROM totals t
JOIN dim_district d USING (district_id)
JOIN top USING (district_id)
JOIN dim_contractor c ON c.contractor_id = top.contractor_id
ORDER BY t.value DESC
