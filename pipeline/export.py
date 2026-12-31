"""Gold: the compact data.json the web page embeds, built from the silver tables."""
import json

from .db import rows


def export_site_data(con, cfg, tenders, downloaded):
    """con: a connection with the silver tables as views."""
    places_of, road_places = {}, {}
    for r in rows(con, "SELECT tender_id, place_id FROM award_place ORDER BY tender_id, position"):
        places_of.setdefault(r["tender_id"], []).append(r["place_id"])
    for r in rows(con, "SELECT road_id, place_id FROM road_place ORDER BY road_id, position"):
        road_places.setdefault(r["road_id"], []).append(r["place_id"])

    column = lambda table, name, order: [r[name] for r in rows(con, f"SELECT {name} FROM {table} ORDER BY {order}")]
    # positional arrays keep the embedded file small; see docs/data_dictionary.md
    works = [[r["tender_id"], r["tender_no"], r["published"], r["work_text"], r["work_type_id"], r["office_id"],
              r["estimate"], r["quoted"], r["contractor_id"], -1 if r["road_id"] is None else r["road_id"], r["chainage"],
              places_of.get(r["tender_id"], []), -1 if r["district_id"] is None else r["district_id"],
              r["later_tender_id"] or 0]
             for r in rows(con, "SELECT *, strftime(published_date, '%Y-%m-%d') AS published FROM awards ORDER BY tender_id")]
    published = sorted(w[2] for w in works)
    out = {
        "meta": {"downloaded": downloaded, "tenders": tenders, "awarded": len(works), "first": published[0], "last": published[-1]},
        "works": works,
        "contractors": column("dim_contractor", "contractor_name", "contractor_id"),
        "groups": [{"kind": r["kind"], "places": road_places.get(r["road_id"], []), "name": r["road_name"]}
                   for r in rows(con, "SELECT * FROM dim_road ORDER BY road_id")],
        "types": column("dim_work_type", "work_type", "work_type_id"),
        "offices": column("dim_office", "office_name", "office_id"),
        "districts": column("dim_district", "district_name", "district_id"),
        "places": [[r["lat"], r["lon"], r["place_name"], r["district_id"], int(r["loose_match"]), r["other_spellings"]]
                   for r in rows(con, "SELECT * FROM dim_place ORDER BY place_id")],
        "aliases": [[r["alias"], r["kind"], r["target_id"]]
                    for r in rows(con, "SELECT * FROM place_alias WHERE target_id IS NOT NULL ORDER BY alias, kind")],
    }
    (cfg.gold / "data.json").write_text(json.dumps(out, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
