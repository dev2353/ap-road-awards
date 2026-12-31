"""Where each run reads from and writes to."""
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "data" / "cache"
SITE_URL = "https://who-built-ap-roads.pages.dev"                  # public address of the hosted page
REPORT_URL = "https://github.com/dev2353/ap-road-awards/issues/new"  # where readers report a mistake


@dataclass(frozen=True)
class Config:
    raw_dir: Path          # portal exports and manifest.csv
    out_dir: Path          # bronze/, silver/ and gold/ are created here
    reference_dir: Path    # hand-maintained corrections and aliases
    gazetteer_zip: Path    # GeoNames IN.zip
    boundaries_dir: Path   # state outlines (GeoJSON)
    page: Path             # the built web page

    @property
    def bronze(self):
        return self.out_dir / "bronze"

    @property
    def silver(self):
        return self.out_dir / "silver"

    @property
    def gold(self):
        return self.out_dir / "gold"

    @property
    def site(self):        # the folder to upload, beside the standalone page
        return self.page.parent / ("sample-site" if self.page.stem == "sample" else "site")


def real_config():
    data = ROOT / "data"
    return Config(data / "raw", data, data / "reference", CACHE / "IN.zip", CACHE, ROOT / "dist" / "index.html")


def sample_config():
    """Made-up tenders shipped with the repository; real places and outlines."""
    sample = ROOT / "data" / "sample"
    return Config(sample, sample / "out", sample, CACHE / "IN.zip", CACHE, ROOT / "dist" / "sample.html")
