"""Add new exports to manifest.csv with their row count and checksum."""
import csv
from datetime import date

from .ingest import export_files, read_export, read_manifest, sha256

FIELDS = ["file_name", "department", "circle_division", "date_range", "row_count", "sha256", "download_date"]


def register(cfg, log=print):
    manifest = read_manifest(cfg.raw_dir) if (cfg.raw_dir / "manifest.csv").exists() else {}
    added = []
    for path in sorted(export_files(cfg.raw_dir)):
        if path.name not in manifest:
            added.append({"file_name": path.name, "row_count": len(read_export(path)), "sha256": sha256(path),
                          "download_date": date.today().isoformat()})
    if added:
        with open(cfg.raw_dir / "manifest.csv", "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore", lineterminator="\n")
            writer.writeheader()
            writer.writerows(list(manifest.values()) + added)
    for row in added:
        log(f"added {row['file_name']} ({row['row_count']} rows). Check download_date and fill in department and date range.")
    if not added:
        log("nothing new to add")
