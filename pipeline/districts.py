"""Present-day districts: which one a point is in, and which one a tender's wording means."""
import re

SHORT = {"YSR": "YSR Kadapa", "Sri Potti Sriramulu Nellore": "Nellore"}

# Before the 2022 reorganisation one old district name covered several current districts.
OLD = {
    "Srikakulam": ["Srikakulam", "Parvathipuram Manyam"],
    "Vizianagaram": ["Vizianagaram", "Parvathipuram Manyam"],
    "Visakhapatnam": ["Visakhapatnam", "Anakapalli", "Alluri Sitharama Raju"],
    "East Godavari": ["East Godavari", "Kakinada", "Konaseema", "Alluri Sitharama Raju"],
    "West Godavari": ["West Godavari", "Eluru", "East Godavari"],
    "Krishna": ["Krishna", "NTR", "Eluru"],
    "Guntur": ["Guntur", "Palnadu", "Bapatla"],
    "Prakasam": ["Prakasam", "Bapatla"],
    "Nellore": ["Nellore", "Tirupati"],
    "Kurnool": ["Kurnool", "Nandyal"],
    "Anantapuramu": ["Anantapuramu", "Sri Sathya Sai"],
    "YSR Kadapa": ["YSR Kadapa", "Annamayya"],
    "Chittoor": ["Chittoor", "Tirupati", "Annamayya"],
}

SPELL = {
    "visakhapatnam": "Visakhapatnam", "vishakapatnam": "Visakhapatnam", "visakahapatnam": "Visakhapatnam", "vsp": "Visakhapatnam",
    "east godavari": "East Godavari", "e.g.": "East Godavari", "west godavari": "West Godavari", "w.g.": "West Godavari",
    "srikakulam": "Srikakulam", "vizianagaram": "Vizianagaram", "krishna": "Krishna", "guntur": "Guntur", "gutur": "Guntur",
    "prakasam": "Prakasam", "spsr nellore": "Nellore", "s.p.s.r nellore": "Nellore", "nellore": "Nellore",
    "kurnool": "Kurnool", "anantapuramu": "Anantapuramu", "ananthapuramu": "Anantapuramu", "ananthapuram": "Anantapuramu",
    "anantapur": "Anantapuramu", "ananthapur": "Anantapuramu", "ysr kadapa": "YSR Kadapa", "ysr": "YSR Kadapa",
    "kadapa": "YSR Kadapa", "cuddapah": "YSR Kadapa", "chittoor": "Chittoor", "chitoor": "Chittoor",
    "kakinada": "Kakinada", "konaseema": "Konaseema", "eluru": "Eluru", "bapatla": "Bapatla", "palnadu": "Palnadu",
    "nandyal": "Nandyal", "ntr": "NTR", "anakapalli": "Anakapalli", "anakapalle": "Anakapalli",
    "alluri sitharama raju": "Alluri Sitharama Raju", "alluri seetharama raju": "Alluri Sitharama Raju", "asr": "Alluri Sitharama Raju",
    "parvathipuram manyam": "Parvathipuram Manyam", "manyam": "Parvathipuram Manyam", "tirupati": "Tirupati", "tirupathi": "Tirupati",
    "annamayya": "Annamayya", "sri sathya sai": "Sri Sathya Sai", "sri satya sai": "Sri Sathya Sai", "sathya sai": "Sri Sathya Sai",
}

# "in Krishna District", "East Godavari Dt." and so on
DISTPAT = re.compile(r"(?:\b(?:in|of)\s+)?(?<![a-z])(" + "|".join(sorted(map(re.escape, SPELL), key=len, reverse=True))
                     + r")\s*(?:district|distrct|dist\b\.?|dt\b\.?)", re.I)


class Districts:
    def __init__(self, outlines):
        self.names = sorted(SHORT.get(f["n"], f["n"]) for f in outlines)
        self.ids = {n: i for i, n in enumerate(self.names)}
        self.rings = []
        for f in outlines:
            for r in f["r"]:
                xs, ys = [p[0] for p in r], [p[1] for p in r]
                self.rings.append((min(xs), max(xs), min(ys), max(ys), r, self.ids[SHORT.get(f["n"], f["n"])]))

    def at(self, lon, lat):
        """District id containing the point (ray casting), or -1."""
        for x0, x1, y0, y1, r, d in self.rings:
            if not (x0 <= lon <= x1 and y0 <= lat <= y1):
                continue
            inside, j = False, len(r) - 1
            for i in range(len(r)):
                (xi, yi), (xj, yj) = r[i], r[j]
                if (yi > lat) != (yj > lat) and lon < (xj - xi) * (lat - yi) / (yj - yi) + xi:
                    inside = not inside
                j = i
            if inside:
                return d
        return -1

    def named_in(self, text):
        """District names written in a tender, in order."""
        return [SPELL[m.group(1).lower()] for m in DISTPAT.finditer(text)]

    def candidates(self, named):
        """Current district ids those written names could refer to."""
        return {self.ids[d] for n in named for d in OLD.get(n, [n]) if d in self.ids}
