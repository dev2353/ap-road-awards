"""Works that were awarded again later under the same description. A hint only: nothing is dropped."""
import re

CALL = re.compile(r"\(?\s*\b(?:\d+\s*(?:st|nd|rd|th)|first|second|third|fourth|fifth)\s*\.?\s*call\b\s*\)?")
JOINING = {"to", "of", "the", "at", "in", "and", "on", "for"}
SPECIFIC = 40  # shorter descriptions could fit many different jobs
CLOSE = 0.8    # the smaller estimate must be at least this share of the larger one


def description_key(text):
    """The description without call markers, joining words, case and punctuation."""
    words = [w for w in re.findall(r"[a-z]+|\d+", CALL.sub(" ", text.lower())) if w not in JOINING]
    # a mark between neighbouring numbers, so that km 1/12 and km 11/2 stay different
    return "".join(("-" if i and w.isdigit() and words[i - 1].isdigit() else "") + w for i, w in enumerate(words))


def may_repeat(a, b):
    """Published on another day (same-day twins are usually separate packages) for a similar estimate."""
    low, high = sorted((a["estimate"] or 0, b["estimate"] or 0))
    return a["published_date"] < b["published_date"] and low > 0 and low >= CLOSE * high


def later_awards(works):
    """{earlier tender_id: next later tender_id} for works of one type with the same description."""
    alike, later = {}, {}
    for w in sorted(works, key=lambda w: (w["published_date"], w["tender_id"])):
        text = description_key(w["work_text"])
        if len(text) < SPECIFIC:
            continue
        group = alike.setdefault((w["work_type_id"], text), [])
        earlier = next((e for e in reversed(group) if may_repeat(e, w) and e["tender_id"] not in later), None)
        if earlier:
            later[earlier["tender_id"]] = w["tender_id"]
        group.append(w)
    return later
