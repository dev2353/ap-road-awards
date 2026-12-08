"""Reading road names, sections and spot locations out of work descriptions."""
import re

from .gazetteer import STOP

CAPTOK = re.compile(r"^[A-Z][\w\.\-]*$")
CONN = {"to", "via", "(via)", "-", "&", "and", "–"}
GENERIC = STOP | {"mtc", "mtc.", "by", "a", "comprehensive", "to"}
NAME = r"[A-Z][A-Za-z\.]*(?:\s[A-Z][A-Za-z\.]+){0,2}"
SEP = r"\s*(?:-|–|\bto\b|\bvia\b|\(via\))\s*"
CHAIN = rf"{NAME}(?:{SEP}{NAME})+"

SECTION = re.compile(r"\bsection\s*[,\.\-:]?\s*([A-Za-z][A-Za-z\.]*(?:\s[A-Za-z\.]+){0,2}?)(?=\s*(?:[\-\d,\.\(]|$|\bfor\b|\bin\b|\bof\b|\bpackage\b|\bsection\b))", re.I)
SPOT = [re.compile(p) for p in (
    rf"\b(?:at|At|AT|near|Near|NEAR)\s+({NAME})",
    rf"({NAME})\s+(?:[Tt]own|TOWN|[Vv]illage|VILLAGE|[Mm]andal|MANDAL)\b",
    rf"\b(?:[Ss]ub[ -]?[Dd]ivision)\s*,?\s*({NAME})",
    rf",\s*({NAME})\s+(?:in|of)\s+",
)]
# the issuing office's town is not where the work is
OFFICE_PHRASE = re.compile(r"\b(?:N\.?H\.?|National Highways?|Electrical)\s*,?\s*(?:Sub[ -]?)?(?:Division|Circle)\s*,?\s*[A-Za-z]+", re.I)
CHAINAGE = re.compile(r"(k\.?m\.?\s*[\d\.]+(?:\s*/\s*[\d\.]+)?\s*(?:to|-)\s*[\d\.]+(?:\s*/\s*[\d\.]+)?)", re.I)


def clean_text(s):
    """Portal text carries '_x000D_' line-break residue and uneven spacing."""
    return re.sub(r"\s+", " ", str(s).replace("_x000D_", " ")).strip()


def trim(phrase):
    run = phrase.split()
    while run and (run[0].lower().strip(".,()") in GENERIC or run[0].lower() in CONN):
        run.pop(0)
    while run and (run[-1].lower() in CONN or run[-1].lower().strip(".,") in ("road", "roads")):
        run.pop()
    out = " ".join(run).strip(" ,.-")
    if all(w in GENERIC or w in ("non", "corenet") for w in re.findall(r"[a-z]+", out.lower())):
        return None
    return out if 3 <= len(out) <= 110 else None


def corridor_phrase(text):
    """The road's name as written, or None."""
    m = re.search(r"^(.*?)\s+road\b\s*,?\s*(?:from|at|in)?\s*(?:km|k\.m)", text, re.I)
    if m:
        run = []
        for tok in reversed(m.group(1).split()):
            if CAPTOK.match(tok.strip("(),")) or tok.lower().strip("()") in CONN or re.match(r"^\(.*\)$", tok):
                run.append(tok)
            else:
                break
        got = trim(" ".join(reversed(run)))
        if got:
            return got
    for pat in (rf"[Rr]oad\s+(?:from\s+)?({CHAIN})", rf"({CHAIN})\s+(?:[Rr]oad|ROAD)\b",
                rf"\b(?:of|to)\s+({NAME}\s*[-–]\s*{NAME}(?:{SEP}{NAME})*)"):
        for m in re.finditer(pat, text):
            got = trim(m.group(1))
            if got and re.search(SEP, got):
                return got
    return None


def chain_parts(phrase):
    return [p for p in re.split(r"\s*(?:-|–|\bto\b|\bvia\b|[()&,]|\band\b)\s*", phrase, flags=re.I) if p]


def norm(s):
    s = re.sub(r"\(.*?\)", " ", s.lower())
    s = re.sub(r"[^a-z ]", " ", s)
    s = re.sub(r"\b(to|via|road|the)\b", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def title(s):
    return s.title() if s.isupper() or s.islower() else s
