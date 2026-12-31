"""Checks that stop the run (errors) and numbers worth watching (warnings, metrics)."""
import json
from datetime import date


class QualityError(Exception):
    pass


class Report:
    def __init__(self):
        self.checks = []   # {"stage", "check", "level", "passed", "detail"}
        self.metrics = {}

    def _add(self, stage, check, level, passed, detail):
        self.checks.append({"stage": stage, "check": check, "level": level, "passed": bool(passed), "detail": str(detail)})

    def require(self, stage, check, passed, detail=""):
        self._add(stage, check, "error", passed, detail)

    def warn(self, stage, check, count):
        self._add(stage, check, "warning", count == 0, f"{count} rows")

    def failures(self):
        return [c for c in self.checks if c["level"] == "error" and not c["passed"]]

    def gate(self, cfg):
        """Stop here if any error-level check has failed."""
        if self.failures():
            self.save(cfg)
            lines = [f"  [{c['stage']}] {c['check']}: {c['detail']}" for c in self.failures()]
            raise QualityError("quality checks failed:\n" + "\n".join(lines))

    def markdown(self):
        out = ["# Data quality report", "", "Written by the pipeline on every run.", "", "## Metrics", "", "| Metric | Value |", "|---|---|"]
        out += [f"| {k.replace('_', ' ')} | {v:,} |" for k, v in self.metrics.items()]
        out += ["", "## Checks", "", "| Stage | Check | Level | Result | Detail |", "|---|---|---|---|---|"]
        out += [f"| {c['stage']} | {c['check']} | {c['level']} | {'pass' if c['passed'] else ('FAIL' if c['level'] == 'error' else 'flagged')} | {c['detail']} |"
                for c in self.checks]
        return "\n".join(out) + "\n"

    def save(self, cfg):
        cfg.gold.mkdir(parents=True, exist_ok=True)
        (cfg.gold / "quality.json").write_text(json.dumps({"metrics": self.metrics, "checks": self.checks}, indent=1), encoding="utf-8")
        (cfg.gold / "quality_report.md").write_text(self.markdown(), encoding="utf-8")


def check_silver(con, report, downloaded=""):
    one = lambda q: con.execute(q).fetchone()[0]
    s = "silver"
    n = one("SELECT count(*) - count(DISTINCT tender_id) FROM awards")
    report.require(s, "tender_id is unique", n == 0, f"{n} duplicates")
    n = one("""SELECT count(*) FROM awards WHERE tender_id IS NULL OR published_date IS NULL
               OR work_text IN ('', 'None') OR tender_no IS NULL OR tender_no = 'None'""")
    report.require(s, "required fields are present", n == 0, f"{n} rows")
    if downloaded:
        n = one(f"SELECT count(*) FROM awards WHERE published_date > DATE '{date.fromisoformat(downloaded)}'")
        report.require(s, "nothing published after the latest download", n == 0, f"{n} rows")
    for table, column, dim in (("awards", "contractor_id", "dim_contractor"), ("awards", "office_id", "dim_office"),
                               ("awards", "work_type_id", "dim_work_type"), ("awards", "district_id", "dim_district"),
                               ("awards", "road_id", "dim_road"), ("award_place", "place_id", "dim_place"),
                               ("road_place", "place_id", "dim_place")):
        n = one(f"SELECT count(*) FROM {table} t LEFT JOIN {dim} d USING ({column}) "
                f"WHERE t.{column} IS NOT NULL AND d.{column} IS NULL")
        report.require(s, f"{table}.{column} exists in {dim}", n == 0, f"{n} orphans")

    n = one("""SELECT count(*) FROM awards a LEFT JOIN awards b ON a.later_tender_id = b.tender_id
               WHERE a.later_tender_id IS NOT NULL AND b.tender_id IS NULL""")
    report.require(s, "awards.later_tender_id exists in awards", n == 0, f"{n} orphans")

    report.warn(s, "place alias without a matching place", one("SELECT count(*) FROM place_alias WHERE target_id IS NULL"))
    report.warn(s, "no contractor name", one("""SELECT count(*) FROM awards JOIN dim_contractor USING (contractor_id)
                                                WHERE contractor_name = 'Name not recorded'"""))
    report.warn(s, "no estimate", one("SELECT count(*) FROM awards WHERE estimate <= 0"))
    report.warn(s, "no quoted value", one("SELECT count(*) FROM awards WHERE quoted <= 0"))
    report.warn(s, "quote below -50% or above +10% of estimate", one(
        "SELECT count(*) FROM awards WHERE estimate > 0 AND quoted > 0 AND (quoted - estimate) * 100.0 / estimate NOT BETWEEN -50 AND 10"))
    report.warn(s, "no district", one("SELECT count(*) FROM awards WHERE district_id IS NULL"))


def check_gold(con, report):
    one = lambda q: con.execute(q).fetchone()[0]
    s = "gold"
    n, m = one("SELECT count(*) FROM awards"), one("SELECT coalesce(sum(works), 0) FROM year_trend")
    report.require(s, "year_trend adds up to awards", n == m, f"{m} of {n} works")
    for mart in ("contractor_summary", "district_year"):
        scope = " WHERE district_id IS NOT NULL" if mart == "district_year" else ""
        a, b = one(f"SELECT coalesce(sum(quoted), 0) FROM awards{scope}"), one(f"SELECT coalesce(sum(value), 0) FROM {mart}")
        report.require(s, f"{mart} value reconciles with awards", a == b, f"difference {a - b}")


def collect_metrics(con, report, tenders):
    one = lambda q: con.execute(q).fetchone()[0]
    report.metrics.update({
        "tenders": tenders,
        "awarded": one("SELECT count(*) FROM awards"),
        "contractor_names": one("SELECT count(*) FROM dim_contractor"),
        "places": one("SELECT count(*) FROM dim_place"),
        "road_works": one("SELECT count(*) FROM awards WHERE work_type_id = 0"),
        "road_works_grouped": one("SELECT count(*) FROM awards WHERE work_type_id = 0 AND road_id IS NOT NULL"),
        "road_works_with_place": one("SELECT count(DISTINCT tender_id) FROM award_place JOIN awards USING (tender_id) WHERE work_type_id = 0"),
        "road_groups": one("SELECT count(*) FROM dim_road"),
        "all_works_with_place": one("SELECT count(DISTINCT tender_id) FROM award_place"),
        "works_without_district": one("SELECT count(*) FROM awards WHERE district_id IS NULL"),
        "works_awarded_again": one("SELECT count(later_tender_id) FROM awards"),
        "value_awarded_again": one("SELECT coalesce(sum(quoted), 0) FROM awards WHERE later_tender_id IS NOT NULL"),
    })
