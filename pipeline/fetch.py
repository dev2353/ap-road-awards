"""Download the two public geography sources, once. Tender exports are never downloaded here:
the portal asks for a CAPTCHA, so a person downloads them."""
import urllib.request

GAZETTEER_URL = "https://download.geonames.org/export/dump/IN.zip"
OUTLINE_URL = "https://raw.githubusercontent.com/udit-001/india-maps-data/main/geojson/states/{}.geojson"
HOME_STATE = "andhra-pradesh"
NEIGHBOURS = ("odisha", "chhattisgarh", "telangana", "karnataka", "tamil-nadu")


def _download(url, path):
    if path.exists():
        return
    print("downloading", url)
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(path.suffix + ".part")
    urllib.request.urlretrieve(url, part)
    part.replace(path)


def fetch(cfg):
    _download(GAZETTEER_URL, cfg.gazetteer_zip)
    for name in (HOME_STATE,) + NEIGHBOURS:
        _download(OUTLINE_URL.format(name), cfg.boundaries_dir / f"{name}.geojson")
