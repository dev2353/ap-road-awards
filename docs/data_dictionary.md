# Data dictionary

All amounts are in rupees. All paths are under `data/`.

## bronze/tenders.parquet
Every column of the exports, as text, plus `_source_file`, `_load_order` and `_row`.

## silver/

### awards (one row per awarded Tender ID)
| Column | Meaning |
|---|---|
| tender_id | Portal Tender ID |
| tender_no | Tender notice number |
| published_date | Date published |
| work_text | Name of work, cleaned |
| work_type_id | Roads & bridges, Electrical, Buildings or Other (keyword rule) |
| office_id | Issuing circle or division |
| estimate | Department estimate; 0 = not recorded |
| quoted | Winning quote; 0 = not recorded |
| contractor_id | Grouped by name |
| road_id | Road or maintenance section; null if none could be read |
| chainage | Kilometre range as written |
| district_id | Present-day district (approximate); null if unknown |
| later_tender_id | The next award of the same type with the same description (ignoring case, punctuation, call numbers and small joining words; 40 characters or more), published on another day with an estimate within 20%; null if none. It may be the same work tendered again, or a separate job on the same stretch. Nothing is removed from totals |

### Dimensions and bridges
| Table | Columns |
|---|---|
| dim_contractor | contractor_id, contractor_name, name_key |
| dim_office | office_id, office_name |
| dim_district | district_id, district_name |
| dim_work_type | work_type_id, work_type |
| dim_place | place_id, place_name, lat, lon, district_id, loose_match, other_spellings |
| dim_road | road_id, road_name, kind (corridor or section) |
| award_place | tender_id, place_id, position |
| road_place | road_id, place_id, position |
| place_alias | alias, kind (district or place), target_id (district_id or place_id; null if this data has no such place). From `reference/place_aliases.csv` |

IDs are assigned during a run. They are not stable between runs on different data.

## gold/
| File | Grain |
|---|---|
| district_summary | district, with its top contractor by awarded value |
| district_year | district and year |
| contractor_summary | contractor |
| place_summary | place |
| road_summary | road or section |
| year_trend | year |
| quality.json, quality_report.md | checks and metrics from the run |
| data.json | what the page embeds (below) |

### data.json
`works` holds positional arrays to keep the file small:

`[tender_id, tender_no, published, work_text, work_type_id, office_id, estimate, quoted,
contractor_id, road_id or -1, chainage, [place_id], district_id or -1, later_tender_id or 0]`

`places` holds `[lat, lon, name, district_id, loose_match, other_spellings]`. `contractors`,
`offices`, `districts` and `types` are name lists indexed by ID. `groups` holds roads and sections
as `{kind, places, name}`. `aliases` holds `[alias, "district" or "place", id]`, other names people
type in the search. `meta` holds the download date and counts.
