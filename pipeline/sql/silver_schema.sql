-- Silver model: one fact table, its dimensions and two bridge tables.
CREATE TABLE awards (
    tender_id       BIGINT,
    tender_no       VARCHAR,
    published_date  DATE,
    work_text       VARCHAR,
    work_type_id    INTEGER,
    office_id       INTEGER,
    estimate        BIGINT,   -- rupees; 0 = not recorded
    quoted          BIGINT,   -- rupees; 0 = not recorded
    contractor_id   INTEGER,
    road_id         INTEGER,  -- null = no road or section could be read
    chainage        VARCHAR,
    district_id     INTEGER,  -- null = unknown
    later_tender_id BIGINT    -- next award with the same description; null = none found
);
CREATE TABLE dim_contractor (contractor_id INTEGER, contractor_name VARCHAR, name_key VARCHAR);
CREATE TABLE dim_office     (office_id INTEGER, office_name VARCHAR);
CREATE TABLE dim_district   (district_id INTEGER, district_name VARCHAR);
CREATE TABLE dim_work_type  (work_type_id INTEGER, work_type VARCHAR);
CREATE TABLE dim_place (
    place_id        INTEGER,
    place_name      VARCHAR,
    lat             DOUBLE,
    lon             DOUBLE,
    district_id     INTEGER,
    loose_match     BOOLEAN,   -- only ever matched by the looser spelling key
    other_spellings VARCHAR[]
);
CREATE TABLE dim_road    (road_id INTEGER, road_name VARCHAR, kind VARCHAR);  -- corridor | section
CREATE TABLE award_place (tender_id BIGINT, place_id INTEGER, position INTEGER);
CREATE TABLE road_place  (road_id INTEGER, place_id INTEGER, position INTEGER);
CREATE TABLE place_alias (alias VARCHAR, kind VARCHAR, target_id INTEGER);  -- district | place id
