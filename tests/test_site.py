"""The folder to upload: the same works as data.json, split into a small core and text loaded on demand."""
import json
from datetime import date, timedelta

import pytest

import pipeline.page
from conftest import row
from pipeline.config import SITE_URL
from pipeline.run import run
from pipeline.site import build_site

ROAD = "Special repairs to Anakapalli - Chodavaram road from Km 2/0 to 6/0 in Anakapalli District"
PAGE = "<script>D=[__DATA__];G=__GEO__;H=__HOSTED__;</script><a href='__SITE_URL__'></a><a href='__REPORT_URL__'></a>"


@pytest.fixture
def built(world, tmp_path, monkeypatch):
    template = tmp_path / "template.html"
    template.write_text(PAGE, encoding="utf-8")
    monkeypatch.setattr(pipeline.page, "TEMPLATE", template)
    old = {**row(3, "Construction of a shed at Nowhere </script> __HOSTED__"), "Published Date": "01/12/2015"}
    world.export("a.csv", [row(7, ROAD), row(1, ROAD + " ఆం"), old], "2024-05-01")
    run(world.cfg, log=lambda *a: None)
    return world.cfg


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def hosted(cfg):
    html = (cfg.site / "index.html").read_text(encoding="utf-8")
    return html, json.loads(html.split("H=")[1].split(";</script>")[0])


def decode(core, text):
    """What the page does: columns and text back into the positional arrays of data.json."""
    c, later = core["works"], dict(core["works"]["later"])
    tender, out = 0, []
    for i, step in enumerate(c["id"]):
        tender += step
        number, words, km = text[str(tender)]
        out.append([tender, number, (date(2016, 1, 1) + timedelta(c["day"][i])).isoformat(), words, c["ty"][i],
                    c["off"][i], c["est"][i], c["q"][i], c["c"][i], c["g"][i], km, c["pl"][i], c["d"][i]]
                   + ([later[i]] if i in later else []))
    return out


def test_hosted_index_holds_no_works(built):
    html, paths = hosted(built)
    assert "D=[];" in html and "shed" not in html and "__" not in html
    assert paths["all"] == paths["core"].replace("core.json", "text.json") and (built.site / paths["dir"]).is_dir()
    assert built.site.name == "site" and built.site.parent == built.page.parent


def test_core_and_text_rebuild_every_work_exactly(built):
    data, paths = load(built.gold / "data.json"), hosted(built)[1]
    core, text = load(built.site / paths["core"]), load(built.site / paths["all"])
    assert {k: v for k, v in core.items() if k != "works"} == {k: v for k, v in data.items() if k != "works"}
    works = [w[:13] if len(w) > 13 and not w[13] else w for w in data["works"]]   # 0 is left out of "later"
    assert decode(core, text) == works
    assert core["works"]["day"][1] < 0 and core["works"]["id"] == [1, 2, 4]


def test_later_is_written_sparse(built):
    data = load(built.gold / "data.json")
    data["works"] = [w[:13] + [later] for w, later in zip(data["works"], (7, 0, 0))]
    (built.gold / "data.json").write_text(json.dumps(data), encoding="utf-8")
    _, core = build_site(built)
    assert load(core)["works"]["later"] == [[0, 7]]


def test_every_work_is_in_one_shard(built):
    data, paths = load(built.gold / "data.json"), hosted(built)[1]
    seen = []
    for shard in (built.site / paths["dir"]).glob("*.json"):
        district, year = shard.stem.split("-")
        for tender, entry in load(shard).items():
            w = next(w for w in data["works"] if str(w[0]) == tender)
            assert entry == [w[1], w[3], w[10]] == load(built.site / paths["all"])[tender]
            assert (district, year) == ("x" if w[12] < 0 else str(w[12]), w[2][:4])
            seen.append(int(tender))
    assert sorted(seen) == [w[0] for w in data["works"]]


def test_standalone_page_still_holds_everything(built):
    html = built.page.read_text(encoding="utf-8")
    embedded = html.split("D=[")[1].split("];G=")[0]
    assert json.loads(embedded) == load(built.gold / "data.json")   # "<\/" reads back as "</"
    assert "H=null;" in html and SITE_URL in html and "</script> __HOSTED__" not in html


def test_static_files_carry_the_site_address(built):
    for name in ("robots.txt", "sitemap.xml", "404.html", "favicon.svg", "favicon.ico", "apple-touch-icon.png",
                 "og.png", "_headers"):
        assert (built.site / name).is_file(), name
    assert f"Sitemap: {SITE_URL}/sitemap.xml" in (built.site / "robots.txt").read_text(encoding="utf-8")
    assert f"<loc>{SITE_URL}/</loc>" in (built.site / "sitemap.xml").read_text(encoding="utf-8")
    assert "__SITE_URL__" not in (built.site / "404.html").read_text(encoding="utf-8")


def test_rebuild_drops_old_files_but_never_deletes_a_foreign_folder(built):
    (built.site / "stale.txt").write_text("x", encoding="utf-8")
    build_site(built)
    assert not (built.site / "stale.txt").exists()
    (built.site / ".pipeline-site").unlink()
    with pytest.raises(RuntimeError, match="not made by this pipeline"):
        build_site(built)
    assert (built.site / "index.html").is_file()
