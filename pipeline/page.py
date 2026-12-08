"""site/template.html + data -> one standalone HTML file that opens by double-click."""
from .config import ROOT

TEMPLATE = ROOT / "site" / "template.html"


def build_page(cfg):
    embed = lambda p: p.read_text(encoding="utf-8").replace("</", "<\\/")
    html = TEMPLATE.read_text(encoding="utf-8")
    html = html.replace("__DATA__", embed(cfg.gold / "data.json")).replace("__GEO__", embed(cfg.silver / "geo.json"))
    cfg.page.parent.mkdir(parents=True, exist_ok=True)
    cfg.page.write_text(html, encoding="utf-8")
    return cfg.page
