"""A tiny, offline world: two square districts, four places and a few made-up tenders."""
import csv
import hashlib
import json
import sys
import zipfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pipeline.config import Config  # noqa: E402
from pipeline.fetch import HOME_STATE, NEIGHBOURS  # noqa: E402
from pipeline.ingest import COLUMNS  # noqa: E402

PLACES = [  # name, lat, lon, population
    ("Anakapalli", 17.69, 83.00, 86000), ("Chodavaram", 17.83, 82.94, 25000),
    ("Tenali", 16.24, 80.64, 164000), ("Ponnur", 16.07, 80.55, 59000),
]


def square(name, lon0, lat0, lon1, lat1):
    ring = [[lon0, lat0], [lon1, lat0], [lon1, lat1], [lon0, lat1], [lon0, lat0]]
    return {"properties": {"district": name}, "geometry": {"type": "Polygon", "coordinates": [ring]}}


def row(tender_id, work, status="Awarded", contractor="Alpha Constructions", estimate="1,00,000", quoted="95,000"):
    values = [str(tender_id), f"T/{tender_id}", "05/03/2024", "", work, "Works", "R&B", "EE OFFICE ANAKAPALLI",
              estimate, contractor, quoted, status]
    return dict(zip(["Tender ID", "Tender No", "Published Date", "Bid Submission Closing Date", "Name Of Work",
                     "Tender Category", "Department Name", "Circle / Devision", "Estimated Contract value",
                     "Awarded Company Name", "Quoted Value", "Tender Status"], values))


class World:
    def __init__(self, tmp):
        self.raw = tmp / "raw"
        self.reference = tmp / "reference"
        cache = tmp / "cache"
        for folder in (self.raw, self.reference, cache):
            folder.mkdir()
        shapes = [square("Anakapalli", 82.5, 17.4, 83.4, 18.1), square("Guntur", 80.2, 15.9, 80.9, 16.5)]
        (cache / f"{HOME_STATE}.geojson").write_text(json.dumps({"features": shapes}), encoding="utf-8")
        for name in NEIGHBOURS:
            (cache / f"{name}.geojson").write_text('{"features": []}', encoding="utf-8")
        lines = []
        for i, (name, lat, lon, pop) in enumerate(PLACES, 1):
            c = [str(i), name, name, "", str(lat), str(lon), "P", "PPL", "IN", "", "02", "", "", "", str(pop), "", "", "", ""]
            lines.append("\t".join(c))
        with zipfile.ZipFile(cache / "IN.zip", "w") as z:
            z.writestr("IN.txt", "\n".join(lines) + "\n")
        self.cfg = Config(self.raw, tmp / "out", self.reference, cache / "IN.zip", cache, tmp / "out" / "page.html")
        self.manifest = []

    def export(self, name, rows, download_date):
        path = self.raw / name
        with open(path, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        self.manifest.append({"file_name": name, "row_count": len(rows),
                              "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "download_date": download_date})
        with open(self.raw / "manifest.csv", "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(self.manifest[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(self.manifest)
        assert set(COLUMNS) <= set(rows[0])


@pytest.fixture
def world(tmp_path):
    return World(tmp_path)
