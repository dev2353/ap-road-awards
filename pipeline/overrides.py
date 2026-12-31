"""Hand-maintained fixes, kept in version control and applied last, so re-runs keep them."""
import csv

from .classify import TYPES


def _read(path):
    if not path.exists():
        return []
    with open(path, encoding="utf-8-sig", newline="") as f:
        return [{k: (v or "").strip() for k, v in row.items()} for row in csv.DictReader(f)]


def load_aliases(reference_dir):
    return {r["raw_name"]: r["canonical_name"]
            for r in _read(reference_dir / "contractor_aliases.csv") if r["raw_name"] and r["canonical_name"]}


def load_corrections(reference_dir, districts):
    """tender_id -> {"work_type": id, "district": id}. A typo stops the run."""
    out = {}
    for row in _read(reference_dir / "corrections.csv"):
        if not row["tender_id"]:
            continue
        fix = {}
        if row.get("work_type"):
            if row["work_type"] not in TYPES:
                raise ValueError(f"corrections.csv: unknown work_type {row['work_type']!r}; use one of {TYPES}")
            fix["work_type"] = TYPES.index(row["work_type"])
        if row.get("district"):
            if row["district"] not in districts.ids:
                raise ValueError(f"corrections.csv: unknown district {row['district']!r}")
            fix["district"] = districts.ids[row["district"]]
        out[int(row["tender_id"])] = fix
    return out


def load_place_aliases(reference_dir, districts):
    """(alias, kind, place name or None, district id or None). A typo stops the run."""
    out = []
    for row in _read(reference_dir / "place_aliases.csv"):
        alias, kind, name, district = (row.get(k, "") for k in ("alias", "kind", "name", "district"))
        if not alias:
            continue
        if kind not in ("district", "place"):
            raise ValueError(f"place_aliases.csv: unknown kind {kind!r}; use district or place")
        if kind == "district":
            district, name = name, None
        if (kind == "district" or district) and district not in districts.ids:
            raise ValueError(f"place_aliases.csv: unknown district {district!r}")
        out.append((alias, kind, name, districts.ids.get(district)))
    return out
