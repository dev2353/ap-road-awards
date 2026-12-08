"""State outlines -> simplified silver/geo.json for the map and for point-in-district tests."""
import json
import math

from .fetch import HOME_STATE, NEIGHBOURS

BOX = (76.6, 84.9, 12.5, 19.3)  # lon min, lon max, lat min, lat max


def simplify(pts, tol):
    """Douglas-Peucker line simplification."""
    if len(pts) < 3:
        return pts
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        ax, ay = pts[a]
        bx, by = pts[b]
        dx, dy = bx - ax, by - ay
        length = math.hypot(dx, dy)
        far, at = -1, -1
        for i in range(a + 1, b):
            px, py = pts[i]
            d = math.hypot(px - ax, py - ay) if length == 0 else abs(dy * px - dx * py + bx * ay - by * ax) / length
            if d > far:
                far, at = d, i
        if far > tol:
            keep[at] = True
            stack.append((a, at))
            stack.append((at, b))
    return [p for p, k in zip(pts, keep) if k]


def _outer_rings(geom):
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    for poly in polys:
        yield from poly[:1]


def _in_box(ring):
    xs, ys = [p[0] for p in ring], [p[1] for p in ring]
    return not (max(xs) < BOX[0] or min(xs) > BOX[1] or max(ys) < BOX[2] or min(ys) > BOX[3])


def _load(path, tol):
    out = []
    for feature in json.loads(path.read_text(encoding="utf-8"))["features"]:
        props = feature["properties"]
        name = props.get("district") or props.get("dt_name") or props.get("st_nm")
        rings = []
        for ring in _outer_rings(feature["geometry"]):
            if not _in_box(ring):
                continue
            s = simplify([(round(x, 4), round(y, 4)) for x, y in ring], tol)
            if len(s) >= 4:
                rings.append([[round(x, 3), round(y, 3)] for x, y in s])
        if rings:
            out.append({"n": name, "r": rings})
    return out


def build_boundaries(cfg):
    home = _load(cfg.boundaries_dir / f"{HOME_STATE}.geojson", 0.006)
    others = []
    for name in NEIGHBOURS:
        others += _load(cfg.boundaries_dir / f"{name}.geojson", 0.025)
    geo = {"ap": home, "oth": others}
    cfg.silver.mkdir(parents=True, exist_ok=True)
    (cfg.silver / "geo.json").write_text(json.dumps(geo, separators=(",", ":")), encoding="utf-8")
    return geo
