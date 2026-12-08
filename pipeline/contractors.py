"""Contractors have no ID on the portal, so they are grouped by a normalised name."""
import collections
import re

from .roads import clean_text

MISSING = "Name not recorded"


def shown_name(raw):
    return re.sub(r"^\s*m\s*/\s*s\.?\s*", "", clean_text(raw or ""), flags=re.I)


def name_key(name):
    return re.sub(r"[^a-z0-9]", "", name.lower().replace("&", "and")) or "?"


class ContractorIndex:
    def __init__(self, aliases=None):
        self.aliases = {name_key(shown_name(a)): b for a, b in (aliases or {}).items()}
        self.ids = {}
        self.names = collections.defaultdict(collections.Counter)

    def add(self, raw):
        shown = shown_name(raw)
        shown = self.aliases.get(name_key(shown), shown)
        k = name_key(shown)
        i = self.ids.setdefault(k, len(self.ids))
        self.names[i][(shown.title() if shown.isupper() or shown.islower() else shown) or MISSING] += 1
        return i

    def table(self):
        return [{"contractor_id": i, "contractor_name": self.names[i].most_common(1)[0][0], "name_key": k}
                for k, i in self.ids.items()]
