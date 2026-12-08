# Data quality report

Written by the pipeline on every run.

## Metrics

| Metric | Value |
|---|---|
| tenders | 59,917 |
| awarded | 43,245 |
| contractor names | 3,354 |
| places | 3,678 |
| road works | 35,134 |
| road works grouped | 27,352 |
| road works with place | 25,712 |
| road groups | 7,856 |
| all works with place | 30,795 |
| works without district | 1,127 |

## Checks

| Stage | Check | Level | Result | Detail |
|---|---|---|---|---|
| bronze | every export is in the manifest | error | pass | all listed |
| bronze | every listed export is present | error | pass | all present |
| bronze | VSKP_Tenders.xlsx: checksum matches manifest | error | pass | 67c9be263af1... |
| bronze | VSKP_Tenders.xlsx: row count matches manifest | error | pass | 2188 read, 2188 expected |
| bronze | VSKP_Tenders.xlsx: expected columns | error | pass | all present |
| bronze | RB_AllAP_2016_2026.xlsx: checksum matches manifest | error | pass | cfef820f4f79... |
| bronze | RB_AllAP_2016_2026.xlsx: row count matches manifest | error | pass | 59915 read, 59915 expected |
| bronze | RB_AllAP_2016_2026.xlsx: expected columns | error | pass | all present |
| silver | tender_id is unique | error | pass | 0 duplicates |
| silver | required fields are present | error | pass | 0 rows |
| silver | nothing published after the latest download | error | pass | 0 rows |
| silver | awards.contractor_id exists in dim_contractor | error | pass | 0 orphans |
| silver | awards.office_id exists in dim_office | error | pass | 0 orphans |
| silver | awards.work_type_id exists in dim_work_type | error | pass | 0 orphans |
| silver | awards.district_id exists in dim_district | error | pass | 0 orphans |
| silver | awards.road_id exists in dim_road | error | pass | 0 orphans |
| silver | award_place.place_id exists in dim_place | error | pass | 0 orphans |
| silver | road_place.place_id exists in dim_place | error | pass | 0 orphans |
| silver | no contractor name | warning | flagged | 15 rows |
| silver | no estimate | warning | flagged | 18 rows |
| silver | no quoted value | warning | flagged | 22 rows |
| silver | quote below -50% or above +10% of estimate | warning | flagged | 4 rows |
| silver | no district | warning | flagged | 1127 rows |
| gold | year_trend adds up to awards | error | pass | 43245 of 43245 works |
| gold | contractor_summary value reconciles with awards | error | pass | difference 0 |
| gold | district_year value reconciles with awards | error | pass | difference 0 |
