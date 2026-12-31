"""End to end on the tiny world: loading rules, model, overrides and quality gates."""
import json

import duckdb
import pytest

from conftest import row
from pipeline.quality import QualityError
from pipeline.run import run

ROAD = "Special repairs to Anakapalli - Chodavaram road from Km 2/0 to 6/0 in Anakapalli District"


def data(world):
    run(world.cfg, log=lambda *a: None)
    return json.loads((world.cfg.gold / "data.json").read_text(encoding="utf-8"))


def query(world, sql):
    return duckdb.connect().execute(sql.format(silver=world.cfg.silver.as_posix(), gold=world.cfg.gold.as_posix())).fetchall()


def test_only_awarded_tenders_and_the_later_export_wins(world):
    world.export("old.csv", [row(1, ROAD, status="Published"), row(2, ROAD, status="Cancelled")], "2024-04-01")
    world.export("new.csv", [row(1, ROAD, quoted="1,05,01,849")], "2024-05-01")
    d = data(world)
    assert d["meta"]["tenders"] == 2 and d["meta"]["awarded"] == 1
    assert query(world, "SELECT tender_id, quoted FROM '{silver}/awards.parquet'") == [(1, 10501849)]


def test_road_places_district_and_marts(world):
    world.export("a.csv", [row(1, ROAD), row(2, ROAD, contractor="Beta Works", quoted="80,000")], "2024-05-01")
    d = data(world)
    road = d["groups"][0]
    assert road["name"] == "Anakapalli – Chodavaram" and len(road["places"]) == 2
    assert d["districts"][d["works"][0][12]] == "Anakapalli"
    assert query(world, "SELECT top_contractor, works FROM '{gold}/district_summary.parquet'") == [("Alpha Constructions", 2)]
    assert (world.cfg.page).read_text(encoding="utf-8").count("__DATA__") == 0


def test_corrections_and_aliases_are_applied_last(world):
    world.export("a.csv", [row(1, ROAD, contractor="Alpha Constn"), row(2, ROAD)], "2024-05-01")
    (world.reference / "contractor_aliases.csv").write_text("raw_name,canonical_name\nAlpha Constn,Alpha Constructions\n", encoding="utf-8")
    (world.reference / "corrections.csv").write_text("tender_id,work_type,district,note\n2,Buildings,Guntur,test\n", encoding="utf-8")
    d = data(world)
    assert d["contractors"] == ["Alpha Constructions"]
    fixed = d["works"][1]
    assert d["types"][fixed[4]] == "Buildings" and d["districts"][fixed[12]] == "Guntur"


def test_altered_export_stops_the_run(world):
    world.export("a.csv", [row(1, ROAD)], "2024-05-01")
    with open(world.raw / "a.csv", "a", encoding="utf-8") as f:
        f.write("\n")
    with pytest.raises(QualityError, match="checksum"):
        data(world)
    assert not (world.cfg.gold / "data.json").exists()


def test_unlisted_export_stops_the_run(world):
    world.export("a.csv", [row(1, ROAD)], "2024-05-01")
    (world.raw / "stray.csv").write_text("x\n", encoding="utf-8")
    with pytest.raises(QualityError, match="manifest"):
        data(world)


def test_publication_after_download_stops_the_run(world):
    world.export("a.csv", [row(1, ROAD)], "2024-01-01")
    with pytest.raises(QualityError, match="published after"):
        data(world)


def test_unreadable_amount_fails_loudly(world):
    world.export("a.csv", [row(1, ROAD, quoted="about 5 lakh")], "2024-05-01")
    with pytest.raises(duckdb.ConversionException):
        data(world)


def test_repeat_awards_are_linked_and_still_counted(world):
    world.export("a.csv", [row(1, ROAD), {**row(2, ROAD.replace(" - ", " to ") + " (2nd Call)"), "Published Date": "05/04/2024"},
                           row(3, ROAD.replace("6/0", "8/0"))], "2024-05-01")
    d = data(world)
    assert [w[13] for w in d["works"]] == [2, 0, 0]
    metrics = json.loads((world.cfg.gold / "quality.json").read_text(encoding="utf-8"))["metrics"]
    assert metrics["works_awarded_again"] == 1 and metrics["value_awarded_again"] == 95000
    assert query(world, "SELECT sum(works) FROM '{gold}/year_trend.parquet'") == [(3,)]


def test_place_aliases_point_at_districts_and_places(world):
    world.export("a.csv", [row(1, ROAD)], "2024-05-01")
    (world.reference / "place_aliases.csv").write_text(
        "alias,kind,name,district\nVizag,district,Guntur,\nAnakapalle,place,Anakapalli,Anakapalli\n"
        "Bezawada,place,Vijayawada,\n", encoding="utf-8")
    d = data(world)
    found = {alias: (kind, i) for alias, kind, i in d["aliases"]}
    assert set(found) == {"Vizag", "Anakapalle"}  # this data has no Vijayawada
    assert d["districts"][found["Vizag"][1]] == "Guntur"
    assert d["places"][found["Anakapalle"][1]][2] == "Anakapalli"
    checks = json.loads((world.cfg.gold / "quality.json").read_text(encoding="utf-8"))["checks"]
    assert [c["detail"] for c in checks if c["check"] == "place alias without a matching place"] == ["1 rows"]


@pytest.mark.parametrize("line", ["Vizag,district,Vizagg,", "Vizag,place,Anakapalli,Nowhere", "Vizag,town,Guntur,"])
def test_a_wrong_place_alias_stops_the_run(world, line):
    world.export("a.csv", [row(1, ROAD)], "2024-05-01")
    (world.reference / "place_aliases.csv").write_text(f"alias,kind,name,district\n{line}\n", encoding="utf-8")
    with pytest.raises(ValueError, match="place_aliases"):
        data(world)
