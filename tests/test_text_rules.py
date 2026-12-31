"""The rules that read free text. Each wording below is the kind seen in tender titles."""
import pytest

from pipeline import roads
from pipeline.classify import BUILDINGS, ELECTRICAL, OTHER, ROADS, work_type
from pipeline.contractors import ContractorIndex, name_key, shown_name
from pipeline.districts import Districts
from pipeline.gazetteer import key
from pipeline.repeats import later_awards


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


ROB = "Construction of ROB at road Km 16/240 of Tenali - Ponnur road"


@pytest.mark.parametrize("text, expected", [
    (ROB + " Sub work: Providing Hire Vehicle to Dy. Executive Engineer", OTHER),
    (ROB + " Sub Work Providing and supply of Desktop Computers", OTHER),
    ("Special repairs to Tenali road. SW: Supply of stationary articles to the Circle office", OTHER),
    ("Widening of Tenali road. Sub work: Hiring charges of private Vehicle for inspection of roads", OTHER),
    ("Widening of Tenali road. Sub work: Supply of commercial Benzene for the Quality Control Lab", OTHER),
    ("Air Conditioning system in the O/o Engineer-in-Chief (R&B) office at MG Road", ELECTRICAL),
    # genuine road works that must not move
    ("Construction of vehicular underpass at Km 2/0 of Tenali - Ponnur road", ROADS),
    ("Widening Tenali - Ponnur road for smooth movement of vehicles", ROADS),
    ("Repairs to Tenali - Ponnur road including hire of machinery", ROADS),
    ("Providing road safety furniture from Km 0/0 to 5/0 of Tenali - Ponnur road", ROADS),
    ("Presurvey estimate and computer evaluation for Widening of Tenali - Ponnur road", ROADS),
    ("Supplying and fixing of KM and HM stones to Major District Roads", ROADS),
])
def test_supplies_for_a_road_office_are_not_road_works(text, expected):
    assert work_type(text) == expected


def award(tender_id, text, published="2020-01-01", work_type_id=ROADS, estimate=100):
    return {"tender_id": tender_id, "estimate": estimate, "published_date": published, "work_text": text, "work_type_id": work_type_id}


BRIDGE = "Construction of bridge at Km 2/4 of Tenali to Ponnur road in Guntur District"


@pytest.mark.parametrize("again", [
    "CONSTRUCTION OF BRIDGE AT KM. 2/4 OF TENALI - PONNUR ROAD IN GUNTUR DISTRICT.",
    BRIDGE + " (2nd Call)",
    BRIDGE + " (3 rd call )",
    BRIDGE,
])
def test_the_same_description_is_linked_to_the_next_award(again):
    assert later_awards([award(2, again, "2021-01-01"), award(1, BRIDGE)]) == {1: 2}


@pytest.mark.parametrize("first, second", [
    (BRIDGE, BRIDGE.replace("2/4", "2/6")),
    (BRIDGE.replace("2/4", "1/12"), BRIDGE.replace("2/4", "11/2")),
    (BRIDGE + " for the year 2018-19", BRIDGE + " for the year 2019-20"),
    (BRIDGE, BRIDGE.replace("Ponnur", "Ponur")),
    ("Repairs to Tenali road", "Repairs to Tenali road"),  # too short to be specific
])
def test_different_descriptions_are_not_linked(first, second):
    assert later_awards([award(1, first), award(2, second, "2021-01-01")]) == {}


def test_links_follow_date_order_and_stay_within_a_type():
    works = [award(9, BRIDGE, "2019-01-01"), award(3, BRIDGE, "2021-01-01"), award(5, BRIDGE, "2020-01-01"),
             award(7, BRIDGE, "2020-06-01", BUILDINGS)]
    assert later_awards(works) == {9: 5, 5: 3}


def test_same_day_twins_and_very_different_estimates_are_not_linked():
    assert later_awards([award(1, BRIDGE), award(2, BRIDGE)]) == {}
    assert later_awards([award(1, BRIDGE), award(2, BRIDGE, "2021-01-01", estimate=130)]) == {}
    assert later_awards([award(1, BRIDGE), award(2, BRIDGE, "2021-01-01", estimate=120)]) == {1: 2}
