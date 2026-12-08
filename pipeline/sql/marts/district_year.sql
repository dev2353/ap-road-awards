SELECT district_id, district_name, year(published_date) AS year,
       count(*) AS works, CAST(sum(quoted) AS BIGINT) AS value
FROM awards
JOIN dim_district USING (district_id)
GROUP BY ALL
ORDER BY district_name, year
