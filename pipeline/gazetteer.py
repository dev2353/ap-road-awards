"""GeoNames places and spelling-tolerant matching of the names written in tenders."""
import collections
import io
import math
import re
import zipfile

Place = collections.namedtuple("Place", "gid name lat lon pop d")

# words that are not place names
STOP = set('''road roads section colony village town office cross junction bridge centre center school college hospital court
bank canal tank hill station market temple new old main state district andhra pradesh highway bus stand port river project camp
police quarters guest house major minor high via from and the of mdr odr sh nh pr rb rr bt cc km limits urban link bypass approach
beach dam gate circle nagar peta puram palem package work works repairs repair maintenance improvements widening strengthening
providing construction periodic annual urgent special intensive patchwork year division sub mandal building buildings complex
hostel government govt block point side area end ring national district's other roads. cdr cdrs mdrs odrs core network culvert
vented causeway flood damage damaged surface renewal formation restoration temporary cyclone emergent electrical inspection
bungalow room hall compound wall park pump house post line coast sea side east west north south upper lower head quarters'''.split())


def key(s):
    """Spelling-tolerant key for Telugu place names written in English."""
    s = re.sub(r"[^a-z]", "", s.lower())
    for a, b in (("tch", "ch"), ("th", "t"), ("dh", "d"), ("bh", "b"), ("kh", "k"), ("gh", "g"),
                 ("ph", "p"), ("sh", "s"), ("w", "v"), ("ee", "i"), ("oo", "u")):
        s = s.replace(a, b)
    s = re.sub(r"(.)\1+", r"\1", s)
    s = re.sub(r"pal[iey]$", "pali", s)
    s = re.sub(r"pet[ae]?$", "pet", s)
    s = re.sub(r"pur(am|amu)?$", "pur", s)
    if len(s) > 5:
        s = re.sub(r"(am|u|a)$", "", s)
    return s


def skeleton(k):
    """First letter plus consonants: the looser fallback key."""
    return k[:1] + re.sub(r"[aeiouy]", "", k[1:])


def km_between(a, lat, lon):
    return math.hypot((a[0] - lat) * 111, (a[1] - lon) * 107)


class Gazetteer:
    def __init__(self, zip_path, districts):
        self.by_key = collections.defaultdict(set)
        self.by_skeleton = collections.defaultdict(set)
        with zipfile.ZipFile(zip_path) as z:
            for line in io.TextIOWrapper(z.open("IN.txt"), encoding="utf-8"):
                c = line.rstrip("\n").split("\t")
                # admin1 "02" is Andhra Pradesh; keep settlements and mandals
                if c[10] != "02" or not (c[6] == "P" and c[7] != "PPLQ" or c[7] == "ADM3"):
                    continue
                lat, lon = float(c[4]), float(c[5])
                d = districts.at(lon, lat)
                if d < 0:
                    continue
                # a mandal (ADM3) ranks below a settlement of the same name
                p = Place(int(c[0]), c[2], lat, lon, int(c[14] or 0) if c[6] == "P" else 0, d)
                for n in [c[1], c[2]] + c[3].split(","):
                    if re.fullmatch(r"[A-Za-z .'\-]{3,}", n):
                        k = key(n)
                        if len(k) >= 3:
                            self.by_key[k].add(p)
                            self.by_skeleton[skeleton(k)].add(p)

    def lookup(self, name, cands, anchor):
        """Best place for a name -> (Place, loose?) or None.
        cands: allowed district ids; anchor: (lat, lon) of the issuing office's town."""
        k = key(name)
        if len(k) < 3:
            return None
        for table, tk, loose in ((self.by_key, k, False), (self.by_skeleton, skeleton(k), True)):
            if loose and (len(tk) < 4 or not (cands or anchor)):
                continue
            hits = table.get(tk, ())
            if cands:
                hits = [h for h in hits if h.d in cands]
            if anchor:
                limit = 80 if loose else (220 if cands else 120)
                hits = [h for h in hits if km_between(anchor, h.lat, h.lon) <= limit]
            elif not cands and len({h.d for h in hits}) > 1:
                continue
            if hits:
                def score(h):
                    far = km_between(anchor, h.lat, h.lon) if anchor else 0
                    return (far - 18 * math.log10(h.pop + 1), h.gid)
                return min(hits, key=score), loose
        return None


class PlaceMatcher:
    """Matches fragments of tender text and remembers what was found."""

    def __init__(self, gazetteer):
        self.gazetteer = gazetteer
        self.spellings = collections.defaultdict(collections.Counter)  # gid -> spellings seen in tenders
        self.found = {}                                                 # gid -> (Place, only ever loose)

    def match(self, part, cands, anchor):
        """A fragment such as 'SC Maruvada' or 'Mogaltur town' -> (Place, loose, text) or None."""
        words = [w.strip(".,'") for w in part.split()]
        words = [w for w in words if w]
        while words and (words[0].lower() in STOP or len(words[0]) <= 2):
            words.pop(0)
        while words and (words[-1].lower() in STOP or len(words[-1]) <= 2):
            words.pop()
        if not words or len(words) > 4:
            return None
        tries = [words] if len(words) < 2 else [words, words[-2:], words[-1:], words[:2], words[:1]]
        for t in tries:
            text = " ".join(t)
            if len(text) < 4 or t[-1].lower() in STOP:
                continue
            r = self.gazetteer.lookup(text, cands, anchor)
            if r:
                return r[0], r[1], text
        return None

    def record(self, m):
        if not m:
            return None
        p, loose, text = m
        self.spellings[p.gid][text.title() if text.isupper() or text.islower() else text] += 1
        self.found[p.gid] = (p, loose and self.found.get(p.gid, (p, True))[1])
        return p.gid

    def find(self, part, cands, anchor):
        return self.record(self.match(part, cands, anchor))

    def find_chain(self, parts, cands, anchor):
        """Places along one road must be near each other: re-read each name next to the surest one."""
        first = [self.match(p, cands, anchor) for p in parts]
        got = [m for m in first if m]
        if got and len(parts) > 1:
            ref = max(got, key=lambda m: (not m[1], m[0].pop))
            here = (ref[0].lat, ref[0].lon)

            def near(part, m):
                if m is ref:
                    return m
                for c in (cands, set()):
                    n = self.match(part, c, here)
                    if n and km_between(here, n[0].lat, n[0].lon) <= 100:
                        return n
                return None

            first = [near(p, m) for p, m in zip(parts, first)]
        return [self.record(m) for m in first]
