"""The rules that read free text. Each wording below is the kind seen in tender titles."""
import pytest

from pipeline import roads
from pipeline.classify import BUILDINGS, ELECTRICAL, ROADS, work_type
from pipeline.contractors import ContractorIndex, name_key, shown_name
from pipeline.districts import Districts
from pipeline.gazetteer import key


@pytest.mark.parametrize("a, b", [("Anakapalli", "Anakapalle"), ("Palamaner", "Palamaneru"),
                                  ("Bobbili", "Bobili"), ("Yellamanchili", "Yelamanchili"), ("Gudivada", "Gudivaada")])
def test_spelling_variants_share_a_key(a, b):
    assert key(a) == key(b)


@pytest.mark.parametrize("text, expected", [
    ("Periodic renewal to Tenali - Ponnur road from Km 0/0 to 4/0", ROADS),
    ("Providing electrical installations to the guest house", ELECTRICAL),
    ("Repairs to office building at Tenali", BUILDINGS),
])
def test_work_type(text, expected):
    assert work_type(text) == expected


def test_road_name_and_its_places():
    phrase = roads.corridor_phrase("Special repairs to Anakapalli - Chodavaram road from Km 2/0 to 6/0")
    assert phrase == "Anakapalli - Chodavaram"
    assert roads.chain_parts(phrase) == ["Anakapalli", "Chodavaram"]


def test_portal_line_break_residue_is_removed():
    assert roads.clean_text("Repairs_x000D_\n to   road ") == "Repairs to road"


def test_contractor_names_that_differ_only_in_style_are_one():
    assert name_key(shown_name("M/s. A & B Constructions")) == name_key(shown_name("a and b constructions"))


def test_alias_merges_two_spellings():
    index = ContractorIndex({"Alpha Constn": "Alpha Constructions"})
    assert index.add("Alpha Constructions") == index.add("ALPHA CONSTN")


def test_old_district_name_covers_the_new_districts():
    names = ["Guntur", "Palnadu", "Bapatla"]
    districts = Districts([{"n": n, "r": []} for n in names])
    assert districts.named_in("road in Guntur District") == ["Guntur"]
    assert districts.candidates(["Guntur"]) == {districts.ids[n] for n in names}
