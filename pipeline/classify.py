"""Type of work, by keyword on the main work text."""
import re

TYPES = ["Roads & bridges", "Electrical", "Buildings", "Other"]
ROADS, ELECTRICAL, BUILDINGS, OTHER = range(4)

ELEC = re.compile(r"electri|\be\.?i\.?\b|elevator|\blifts?\b|air.?condition|cctv|wifi|epabx|rewiring|generator|\bups\b|street ?light|lighting|internet|networking|\bfans?\b|fire fighting|solar", re.I)
ROAD = re.compile(r"\broads?\b|highway|\bmdrs?\b|\bodrs?\b|\bcdrs?\b|\bfdr\b|\bsh\b|\bnh\s*-?\s*\d|\bk\.?m\.?\s*\d|bridge|culvert|\brob\b|bypass|patch|\bbt\b|\bcc\b|flood damage", re.I)
BLDG = re.compile(r"quarter|bungalow|bunglow|court|hostel|college|centre|center|office|school|\biti\b|building|toilet|hospital|health|guest house|compound|hall|room|police|collectorate|library|stadium|renovat|whitewash|painting|repairs to", re.I)
NOT_ROAD = re.compile(r"quarter|bungalow|bunglow|court complex|hostel|primary health|college|vehicle", re.I)


def work_type(text):
    main = re.split(r"sub[\s-]*work", text, flags=re.I)[0]
    if ROAD.search(main) and not NOT_ROAD.search(main):
        return ROADS
    if ELEC.search(main):
        return ELECTRICAL
    if BLDG.search(main):
        return BUILDINGS
    return OTHER
