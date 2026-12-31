"""site/template.html + data -> one standalone HTML file that opens by double-click."""
from .config import REPORT_URL, ROOT, SITE_URL

TEMPLATE = ROOT / "site" / "template.html"


def embed(path):
    """File text that is safe to place inside a <script> element."""
    return path.read_text(encoding="utf-8").replace("</", "<\\/")


def render(cfg, data="", hosted="null"):
    html = TEMPLATE.read_text(encoding="utf-8")
    # short marks first and the data last, so text inside the data is never substituted
    for mark, value in (("__HOSTED__", hosted), ("__SITE_URL__", SITE_URL), ("__REPORT_URL__", REPORT_URL),
                        ("__GEO__", embed(cfg.silver / "geo.json")), ("__DATA__", data)):
        html = html.replace(mark, value)
    return html


def build_page(cfg):
    cfg.page.parent.mkdir(parents=True, exist_ok=True)
    cfg.page.write_text(render(cfg, data=embed(cfg.gold / "data.json")), encoding="utf-8")
    return cfg.page
