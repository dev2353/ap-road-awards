"""Bronze: every row of every export, unchanged, with where it came from.

The manifest is the contract: a file that is missing, altered or short stops the run."""
import csv
import hashlib
import warnings

import pandas as pd

from .db import connect, write_parquet

warnings.filterwarnings("ignore", message="Workbook contains no default style")

COLUMNS = ["Tender ID", "Tender No", "Published Date", "Name Of Work", "Circle / Devision",
           "Estimated Contract value", "Awarded Company Name", "Quoted Value", "Tender Status"]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def read_manifest(raw_dir):
    with open(raw_dir / "manifest.csv", encoding="utf-8-sig", newline="") as f:
        return {r["file_name"]: r for r in csv.DictReader(f)}


def export_files(raw_dir):
    """Exports directly in raw_dir (sub-folders such as incoming/ are not loaded)."""
    return [p for p in raw_dir.iterdir()
            if p.suffix.lower() in (".xlsx", ".csv") and p.name not in ("manifest.csv", "corrections.csv", "contractor_aliases.csv",
                                                                     "place_aliases.csv")]


def read_export(path):
    if path.suffix.lower() == ".csv":
        return pd.read_csv(path, dtype=str, encoding="utf-8-sig")
    return pd.read_excel(path, dtype=str)


def ingest(cfg, report):
    manifest = read_manifest(cfg.raw_dir)
    files = export_files(cfg.raw_dir)
    listed = {n for n in manifest if "/" not in n}
    present = {p.name for p in files}
    report.require("bronze", "every export is in the manifest", present <= listed, ", ".join(sorted(present - listed)) or "all listed")
    report.require("bronze", "every listed export is present", listed <= present, ", ".join(sorted(listed - present)) or "all present")
    report.gate(cfg)
    if not files:
        report.require("bronze", "there is something to load", False, f"no exports in {cfg.raw_dir}")
        report.gate(cfg)

    # a later download wins when the same tender appears twice
    files.sort(key=lambda p: (manifest[p.name].get("download_date", ""), p.name))
    frames = []
    for order, path in enumerate(files):
        entry = manifest[path.name]
        digest = sha256(path)
        report.require("bronze", f"{path.name}: checksum matches manifest", digest == entry["sha256"], digest[:12] + "...")
        df = read_export(path)
        report.require("bronze", f"{path.name}: row count matches manifest", len(df) == int(entry["row_count"]),
                       f"{len(df)} read, {entry['row_count']} expected")
        missing = [c for c in COLUMNS if c not in df.columns]
        report.require("bronze", f"{path.name}: expected columns", not missing, ", ".join(missing) or "all present")
        frames.append(df.assign(_source_file=path.name, _load_order=order, _row=range(len(df))))
    report.gate(cfg)

    raw = pd.concat(frames, ignore_index=True)
    con = connect()
    con.register("raw", raw)
    write_parquet(con, "raw", cfg.bronze / "tenders.parquet")
    last = max((m.get("download_date", "") for m in manifest.values()), default="")
    return {"files": [p.name for p in files], "rows": len(raw), "downloaded": last}
