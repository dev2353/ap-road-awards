"""Silver: typed awards (SQL) plus everything read from free text (Python).

Type of work, road, place and district are all approximate."""
import collections
import re

import pandas as pd

from . import roads
from .classify import ROADS, TYPES, work_type
from .contractors import ContractorIndex
from .db import connect, rows, sql_text, view, write_parquet
from .districts import DISTPAT, Districts
from .gazetteer import Gazetteer, PlaceMatcher, key, km_between
from .offices import office_info
from .overrides import load_aliases, load_corrections, load_place_aliases
from .repeats import later_awards

SILVER_TABLES = ("awards", "dim_contractor", "dim_office", "dim_district", "dim_work_type",
                 "dim_place", "dim_road", "award_place", "road_place", "place_alias")


def typed_awards(cfg):
    con = connect()
    view(con, "bronze", cfg.bronze / "tenders.parquet")
    con.execute(sql_text("silver_awards.sql"))
    tenders = con.execute("SELECT count(*) FROM latest").fetchone()[0]
    return rows(con, "SELECT * FROM awarded ORDER BY tender_id"), tenders


class Enricher:
    def __init__(self, cfg, outlines):
        self.districts = Districts(outlines)
        self.gazetteer = Gazetteer(cfg.gazetteer_zip, self.districts)
        self.places = PlaceMatcher(self.gazetteer)
        self.contractors = ContractorIndex(load_aliases(cfg.reference_dir))
        self.corrections = load_corrections(cfg.reference_dir, self.districts)
        self.place_aliases = load_place_aliases(cfg.reference_dir, self.districts)
        self.offices = {}        # label -> id
        self._office_cache = {}  # raw office name -> office_info
        self.groups = []         # roads and maintenance sections
        self._group_ids = {}
        self.group_names = collections.defaultdict(collections.Counter)

    def _office(self, raw):
        if raw not in self._office_cache:
            self._office_cache[raw] = office_info(raw, self.gazetteer)
        label, anchor, territorial = self._office_cache[raw]
        return self.offices.setdefault(label, len(self.offices)), label, anchor, territorial

    def _group(self, k, kind, places):
        if k not in self._group_ids:
            self._group_ids[k] = len(self.groups)
            self.groups.append({"kind": kind, "places": places, "parts": None})
        return self._group_ids[k]

    def _road(self, body, cands, anchor, office_label):
        """Road or maintenance section for a road work -> (group id or None, place ids)."""
        phrase = roads.corridor_phrase(body)
        section = roads.SECTION.search(body)
        if phrase and not (section and not re.search(roads.SEP, phrase)):
            parts = roads.chain_parts(phrase)
            ids = self.places.find_chain(parts, cands, anchor)
            found = list(dict.fromkeys(i for i in ids if i))[:6]
            if not roads.norm(phrase):
                return None, found
            if len(found) >= 2:
                group_key = ("c", tuple(sorted(found)))
            else:
                group_key = ("c", tuple(sorted(cands)) or office_label, roads.norm(phrase))
            g = self._group(group_key, "corridor", found)
            if len(found) >= 2 and all(ids) and len(found) == len(parts):
                self.groups[g]["parts"] = self.groups[g]["parts"] or list(found)
            self.group_names[g][roads.title(phrase)] += 1
            return g, found
        if section and re.search(r"roads?|mdr|odr|highway", body, re.I):
            hq = self.places.find(section.group(1), cands, anchor)
            if hq:
                g = self._group(("s", hq), "section", [hq])
                self.group_names[g]["R&B section"] += 1
                return g, [hq]
        return None, []

    def work(self, r):
        """One awarded tender -> its enriched record."""
        text = roads.clean_text(r["work_name"])
        office_id, office_label, office_anchor, territorial = self._office(str(r["office_name"]))

        named = self.districts.named_in(text)
        cands = self.districts.candidates(named)
        anchor = office_anchor[:2] if office_anchor and territorial else None
        if anchor and cands and office_anchor[2] not in cands:
            anchor = None  # the text names a district the office town is not in
        body = roads.OFFICE_PHRASE.sub(" ", DISTPAT.sub(" ", text))

        ty = work_type(text)
        group, chainage, places = None, "", []
        if ty == ROADS:
            km = roads.CHAINAGE.search(text)
            chainage = km.group(1) if km else ""
            group, places = self._road(body, cands, anchor, office_label)
        if not places:
            section = roads.SECTION.search(body)
            spots = ([section.group(1)] if section else []) + [m.group(1) for p in roads.SPOT for m in p.finditer(body)]
            for spot in spots:
                found = self.places.find(spot, cands, anchor)
                if found:
                    places = [found]
                    break

        # district: from the place, else the text, else the issuing office
        if places:
            district = self.places.found[places[0]][0].d
        elif named and office_anchor and territorial and office_anchor[2] in cands:
            district = office_anchor[2]
        elif named:
            district = self.districts.ids[named[0]]
        elif office_anchor and territorial:
            district = office_anchor[2]
        else:
            district = None

        fix = self.corrections.get(r["tender_id"], {})
        return {
            "tender_id": r["tender_id"], "tender_no": roads.clean_text(r["tender_no"]),
            "published_date": r["published_date"], "work_text": text,
            "work_type_id": fix.get("work_type", ty), "office_id": office_id,
            "estimate": round(r["estimate"]), "quoted": round(r["quoted"]),
            "contractor_id": self.contractors.add(r["contractor_name"]), "road_id": group,
            "chainage": chainage, "district_id": fix.get("district", district), "places": places,
        }

    def tables(self, works):
        """Merge twin gazetteer entries, number places densely and lay out the silver tables."""
        found, spellings = self.places.found, self.places.spellings
        # GeoNames can list one town twice (e.g. 'Kalahasti' and 'Srikalahasti'): merge near-identical neighbours
        count = collections.Counter(i for w in works for i in w["places"])
        same, kept = {}, []
        for gid, _ in sorted(count.items(), key=lambda kv: (-found[kv[0]][0].pop, -kv[1], kv[0])):
            p = found[gid][0]
            a = key(p.name)
            twin = next((q for q in kept if km_between((q.lat, q.lon), p.lat, p.lon) <= 4
                         and (a.endswith(key(q.name)) or key(q.name).endswith(a))), None)
            if twin:
                same[gid] = twin.gid
                spellings[twin.gid].update(spellings[gid])
            else:
                kept.append(p)

        def merged(ids):
            return list(dict.fromkeys(same.get(i, i) for i in ids))

        for w in works:
            w["places"] = merged(w["places"])
        for g in self.groups:
            g["places"] = merged(g["places"])
            g["parts"] = g["parts"] and merged(g["parts"])

        used = sorted({i for w in works for i in w["places"]} | {i for g in self.groups for i in g["places"]})
        pid = {gid: n for n, gid in enumerate(used)}
        dim_place = []
        for gid in used:
            p, loose = found[gid]
            label = spellings[gid].most_common(1)[0][0]
            others = sorted({a.lower() for a in list(spellings[gid]) + [p.name]} - {label.lower()})
            dim_place.append({"place_id": pid[gid], "place_name": label, "lat": round(p.lat, 4), "lon": round(p.lon, 4),
                              "district_id": p.d, "loose_match": bool(loose), "other_spellings": others[:6]})

        dim_road, road_place = [], []
        for n, g in enumerate(self.groups):
            ids = [pid[i] for i in g["places"]]
            if g["kind"] == "section":
                name = "R&B section: " + dim_place[ids[0]]["place_name"]
            elif g["parts"]:
                name = " – ".join(dim_place[pid[i]]["place_name"] for i in g["parts"])
            else:
                name = self.group_names[n].most_common(1)[0][0]
            dim_road.append({"road_id": n, "road_name": name, "kind": g["kind"]})
            road_place += [{"road_id": n, "place_id": p, "position": i} for i, p in enumerate(ids)]

        # other names people type -> district or place id; no target = this data does not have the place
        uses = collections.Counter(pid[i] for w in works for i in w["places"])
        place_alias = []
        for alias, kind, name, district in self.place_aliases:
            target = district
            if kind == "place":
                same_name = [p["place_id"] for p in dim_place if p["place_name"].lower() == name.lower()
                             and district in (None, p["district_id"])]
                target = max(same_name, key=uses.__getitem__, default=None)
            place_alias.append({"alias": alias, "kind": kind, "target_id": target})

        later = later_awards(works)
        return {
            "awards": [{**{k: v for k, v in w.items() if k != "places"}, "later_tender_id": later.get(w["tender_id"])}
                       for w in works],
            "place_alias": place_alias,
            "award_place": [{"tender_id": w["tender_id"], "place_id": pid[g], "position": i}
                            for w in works for i, g in enumerate(w["places"])],
            "dim_contractor": self.contractors.table(),
            "dim_office": [{"office_id": i, "office_name": n} for n, i in self.offices.items()],
            "dim_district": [{"district_id": i, "district_name": n} for i, n in enumerate(self.districts.names)],
            "dim_work_type": [{"work_type_id": i, "work_type": n} for i, n in enumerate(TYPES)],
            "dim_place": dim_place, "dim_road": dim_road, "road_place": road_place,
        }


def write_silver(cfg, tables):
    con = connect()
    con.execute(sql_text("silver_schema.sql"))
    for name in SILVER_TABLES:
        columns = [r[0] for r in con.execute(f"DESCRIBE {name}").fetchall()]
        if tables[name]:
            # object dtype keeps missing ids as NULL instead of turning the column into floats
            frame = pd.DataFrame(tables[name], columns=columns).astype(object)
            con.register("incoming", frame)
            con.execute(f"INSERT INTO {name} SELECT * FROM incoming")
            con.unregister("incoming")
        write_parquet(con, name, cfg.silver / f"{name}.parquet")


def enrich(cfg, geo):
    awarded, tenders = typed_awards(cfg)
    e = Enricher(cfg, geo["ap"])
    works = [e.work(r) for r in awarded]
    write_silver(cfg, e.tables(works))
    return tenders
