"""The whole pipeline, in order. Each stage reads what the previous one wrote."""
import gzip
import time

from .boundaries import build_boundaries
from .db import connect, silver_views
from .enrich import enrich
from .export import export_site_data
from .ingest import ingest
from .marts import build_marts
from .page import build_page
from .quality import Report, check_gold, check_silver, collect_metrics
from .site import build_site


def run(cfg, log=print):
    report, start = Report(), time.time()
    step = lambda name: log(f"{time.time() - start:6.1f}s  {name}")

    step("boundaries")
    geo = build_boundaries(cfg)

    step("bronze: load exports and check them against the manifest")
    loaded = ingest(cfg, report)

    step(f"silver: clean and enrich {loaded['rows']:,} rows")
    tenders = enrich(cfg, geo)
    con = connect()
    silver_views(con, cfg)
    check_silver(con, report, loaded["downloaded"])
    report.gate(cfg)

    step("gold: marts")
    con, _ = build_marts(cfg)
    check_gold(con, report)
    report.gate(cfg)
    collect_metrics(con, report, tenders)
    report.save(cfg)

    step("gold: site data and page")
    export_site_data(con, cfg, tenders, loaded["downloaded"])
    build_page(cfg)
    site, core = build_site(cfg)

    flagged = [c for c in report.checks if not c["passed"]]
    step(f"done: {report.metrics['awarded']:,} awarded works, {len(report.checks)} checks, {len(flagged)} flagged")
    log(f"page: {cfg.page}")
    log(f"site folder: {site} (core.json {len(gzip.compress(core.read_bytes(), 6)) / 1024:,.0f} KB gzipped)")
    log(f"quality report: {cfg.gold / 'quality_report.md'}")
    return report
