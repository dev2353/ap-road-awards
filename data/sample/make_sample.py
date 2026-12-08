"""Writes the sample exports. Every tender and contractor here is MADE UP;
only the town names are real, so that place matching has something to find.

    python data/sample/make_sample.py
"""
import csv
import hashlib
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent
COLUMNS = ["Tender ID", "Tender No", "Published Date", "Bid Submission Closing Date", "Name Of Work", "Tender Category",
           "Department Name", "Circle / Devision", "Estimated Contract value", "Awarded Company Name", "Quoted Value",
           "Tender Status"]
AREAS = {  # district: towns
    "Anakapalli": ["Anakapalli", "Narsipatnam", "Chodavaram", "Yelamanchili"],
    "Vizianagaram": ["Vizianagaram", "Bobbili", "Salur", "Gajapathinagaram"],
    "Guntur": ["Guntur", "Tenali", "Ponnur", "Mangalagiri"],
    "Chittoor": ["Chittoor", "Kuppam", "Palamaner", "Punganur"],
    "Kurnool": ["Kurnool", "Adoni", "Yemmiganur", "Pattikonda"],
}
OFFICE = {d: f"EE OFFICE R&B DIVISION {t[0].upper()}" for d, t in AREAS.items()}
FIRMS = [f"Sample Contractor {c} Constructions" for c in "ABCDEFGH"]
TEMPLATES = [
    "Periodic renewal to {a} - {b} road from Km 0/0 to {k}/0 in {d} District",
    "Special repairs to {a} to {b} Road from Km 2/0 to {k}/500 in {d} District",
    "Annual maintenance of roads in R&B Section {a} in {d} District",
    "Construction of culvert at {a} village in {d} District_x000D_",
    "Providing electrical installations to the guest house at {a} in {d} District",
    "Repairs to office building at {a} in {d} District",
]


def grouped(n):
    """12345678 -> 1,23,45,678"""
    s = str(n)
    head, tail = s[:-3], s[-3:]
    parts = []
    while head:
        parts.insert(0, head[-2:])
        head = head[:-2]
    return ",".join(parts + [tail])


def tender(rng, n, year):
    district = rng.choice(list(AREAS))
    a, b = rng.sample(AREAS[district], 2)
    estimate = rng.randrange(100_000, 4_000_000, 1_000)
    return dict(zip(COLUMNS, [
        str(9_000_000 + n), f"SAMPLE/{n:04d}", f"{rng.randint(1, 28):02d}/{rng.randint(1, 12):02d}/{year}", "",
        rng.choice(TEMPLATES).format(a=a, b=b, d=district, k=rng.randint(4, 18)), "Works", "Roads and Buildings (sample)",
        OFFICE[district], grouped(estimate), rng.choice(FIRMS), grouped(round(estimate * rng.uniform(0.9, 1.049))),
        rng.choice(["Awarded"] * 8 + ["Published", "Cancelled"]),
    ]))


def write(name, rows, download_date):
    path = HERE / name
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return {"file_name": name, "department": "sample", "circle_division": "sample", "date_range": "made up",
            "row_count": len(rows), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "download_date": download_date}


def main():
    rng = random.Random(7)
    first = [tender(rng, n, rng.choice([2022, 2023, 2024])) for n in range(1, 301)]
    # a later export: some open tenders have since been awarded (these rows must win), plus new ones
    later = [{**r, "Tender Status": "Awarded"} for r in first if r["Tender Status"] == "Published"]
    later += [tender(rng, n, 2025) for n in range(301, 341)]
    later[-1] = {**later[-1], "Tender Status": "Awarded", "Awarded Company Name": ""}  # shows up as a warning
    entries = [write("sample_first_export.csv", first, "2025-01-15"), write("sample_later_export.csv", later, "2026-01-15")]
    with open(HERE / "manifest.csv", "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(entries[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(entries)


if __name__ == "__main__":
    main()
