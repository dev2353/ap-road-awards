-- One row per Tender ID, taking the newest export; only awarded tenders go forward.
-- CAST (not TRY_CAST) on purpose: an unreadable date or amount stops the run.
CREATE TABLE latest AS
SELECT *
FROM bronze
QUALIFY row_number() OVER (PARTITION BY "Tender ID" ORDER BY _load_order DESC, _row DESC) = 1;

CREATE TABLE awarded AS
SELECT
    CAST("Tender ID" AS BIGINT)                                   AS tender_id,
    "Tender No"                                                   AS tender_no,
    CAST(strptime("Published Date", '%d/%m/%Y') AS DATE)          AS published_date,
    "Name Of Work"                                                AS work_name,
    "Circle / Devision"                                           AS office_name,
    -- amounts use Indian digit grouping, e.g. 1,05,01,849
    coalesce(CAST(nullif(trim(replace(replace("Estimated Contract value", ',', ''), '₹', '')), '') AS DOUBLE), 0) AS estimate,
    coalesce(CAST(nullif(trim(replace(replace("Quoted Value", ',', ''), '₹', '')), '') AS DOUBLE), 0)             AS quoted,
    coalesce("Awarded Company Name", '')                          AS contractor_name
FROM latest
WHERE "Tender Status" = 'Awarded';
