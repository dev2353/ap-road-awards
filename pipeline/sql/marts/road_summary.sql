SELECT r.road_id, r.road_name, r.kind,
       count(*)                          AS works,
       CAST(sum(a.quoted) AS BIGINT)     AS value,
       count(DISTINCT a.contractor_id)   AS contractors,
       min(year(a.published_date))       AS first_year,
       max(year(a.published_date))       AS last_year
FROM awards a
JOIN dim_road r USING (road_id)
GROUP BY ALL
ORDER BY works DESC, r.road_id
