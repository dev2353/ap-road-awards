SELECT p.place_id, p.place_name, d.district_name, p.lat, p.lon,
       count(*)                          AS works,
       CAST(sum(a.quoted) AS BIGINT)     AS value,
       count(DISTINCT a.contractor_id)   AS contractors
FROM award_place ap
JOIN awards a USING (tender_id)
JOIN dim_place p USING (place_id)
JOIN dim_district d ON d.district_id = p.district_id
GROUP BY ALL
ORDER BY works DESC, p.place_id
