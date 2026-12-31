"""Type of work, by keyword on the main work text."""
import re

TYPES = ["Roads & bridges", "Electrical", "Buildings", "Other"]
ROADS, ELECTRICAL, BUILDINGS, OTHER = range(4)

ELEC = re.compile(r"electri|\be\.?i\.?\b|elevator|\blifts?\b|air.?condition|cctv|wifi|epabx|rewiring|generator|\bups\b|street ?light|lighting|internet|networking|\bfans?\b|fire fighting|solar", re.I)
ROAD = re.compile(r"\broads?\b|highway|\bmdrs?\b|\bodrs?\b|\bcdrs?\b|\bfdr\b|\bsh\b|\bnh\s*-?\s*\d|\bk\.?m\.?\s*\d|bridge|culvert|\brob\b|bypass|patch|\bbt\b|\bcc\b|flood damage", re.I)
BLDG = re.compile(r"quarter|bungalow|bunglow|court|hostel|college|centre|center|office|school|\biti\b|building|toilet|hospital|health|guest house|compound|hall|room|police|collectorate|library|stadium|renovat|whitewash|painting|repairs to", re.I)
NOT_ROAD = re.compile(r"quarter|bungalow|bunglow|court complex|hostel|primary health|college|"
                      r"(?<!commercial )(?<!movement of )vehicle(?!s? parking)", re.I)

# Supplies and services bought for a road office, usually as a "Sub work" under a road's name. These look at the whole text.
SUPPLY = re.compile("|".join((
    r"\bcomputers?\b(?!\s+(?:evaluation|aided))", r"\blaptops?\b", r"\bprinters?\b", r"\bscanners?\b", r"\bxerox\b",
    r"station[ae]ry", r"\boffice furniture\b", r"\bfurniture (?:to|for) (?:the )?(?:o ?/ ?o|office)\b",
    # hired vehicles ("vehicular underpass" or "movement of vehicles" do not match)
    r"\b(?:hire|hore|private|inspection) (?:hire )?(?:vehicles?|car)\b", r"\bvehicles? on (?:hire|monthly)", r"\bhire charges element\b",
    r"\bhir(?:e|ing) (?:charges )?(?:of )?(?:(?:a|the|private) )*(?:vehicles?|car)\b",
    # quality control laboratory
    r"\bbenz(?:ene|ine|ne)\b", r"\btesting (?:machine|equipment)\b",
    r"\b(?:maintenance|mtc) of (?:quality control|q\.?c\.?) lab\b",
    r"\bamenities to (?:the )?(?:quality control|q\.?c\.?) lab\b",
    r"(?:quality control|\bq\.?c\b|scientific|\blab\b|soil testing|bitumen)[\w .&()]{0,30}?equip",
    r"equip\w*[\w .&()]{0,50}?(?:quality control|\bq\.?c\b|soil testing)",
)), re.I)
# upkeep of office plant, where "road" is only part of the address or of a wing's name
PLANT = re.compile(r"air.?condition|air coolers?|\bac units?\b|cctv|\bups\b|batter(?:y|ies)|fire fighting", re.I)
PREMISES = re.compile(r"\bo ?/ ?o\b|office|premises|guest", re.I)


def work_type(text):
    main = re.split(r"sub[\s-]*work", text, flags=re.I)[0]
    if ROAD.search(main) and not NOT_ROAD.search(main):
        if SUPPLY.search(text):
            return OTHER
        if PLANT.search(main) and PREMISES.search(main):
            return ELECTRICAL
        return ROADS
    if ELEC.search(main):
        return ELECTRICAL
    if BLDG.search(main):
        return BUILDINGS
    return OTHER
