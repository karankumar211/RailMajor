from typing import List, Tuple

STATION_DATA = [
    {"id": "NDLS", "name": "New Delhi", "platforms": 4, "division": "DLI-DIV", "code": "NDLS", "lat": 28.6139, "lon": 77.2090},
    {"id": "GZB",  "name": "Ghaziabad Jn", "platforms": 4, "division": "DLI-DIV", "code": "GZB", "lat": 28.6692, "lon": 77.4538},
    {"id": "ALJN", "name": "Aligarh Jn", "platforms": 3, "division": "PRYJ-DIV", "code": "ALJN", "lat": 27.8974, "lon": 78.0880},
    {"id": "HRS",  "name": "Hathras Jn", "platforms": 2, "division": "PRYJ-DIV", "code": "HRS", "lat": 27.5968, "lon": 78.0519},
    {"id": "TDL",  "name": "Tundla Jn", "platforms": 4, "division": "PRYJ-DIV", "code": "TDL", "lat": 27.2075, "lon": 78.2415},
    {"id": "FZD",  "name": "Firozabad", "platforms": 2, "division": "PRYJ-DIV", "code": "FZD", "lat": 27.1595, "lon": 78.3957},
    {"id": "ETW",  "name": "Etawah Jn", "platforms": 3, "division": "PRYJ-DIV", "code": "ETW", "lat": 26.7854, "lon": 79.0250},
    {"id": "PHD",  "name": "Phaphund", "platforms": 2, "division": "PRYJ-DIV", "code": "PHD", "lat": 26.5642, "lon": 79.4673},
    {"id": "CNB",  "name": "Kanpur Central", "platforms": 4, "division": "PRYJ-DIV", "code": "CNB", "lat": 26.4547, "lon": 80.3507},
    # Branch line junctions & terminals
    {"id": "MB",   "name": "Moradabad Jn", "platforms": 3, "division": "MB-DIV", "code": "MB", "lat": 28.8389, "lon": 78.7768},
    {"id": "AF",   "name": "Agra Fort", "platforms": 3, "division": "AGC-DIV", "code": "AF", "lat": 27.1795, "lon": 78.0211},
]

MAINLINE_PAIRS: List[Tuple[str, str, float]] = [
    ("NDLS", "GZB", 25.5),
    ("GZB", "ALJN", 106.0),
    ("ALJN", "HRS", 35.0),
    ("HRS", "TDL", 42.0),
    ("TDL", "FZD", 17.0),
    ("FZD", "ETW", 74.5),
    ("ETW", "PHD", 56.0),
    ("PHD", "CNB", 83.0),
]

BRANCH_PAIRS: List[Tuple[str, str, float]] = [
    ("GZB", "MB", 140.0),
    ("TDL", "AF", 23.0),
]

# Trains specification (20 synthetic trains across 4 priority tiers)
TRAIN_TEMPLATES = [
    # Tier 1: Rajdhani / Vande Bharat (Priority 4 in solver)
    {"id": "TR_12423", "num": "12423", "name": "Dibrugarh Rajdhani", "class": "Rajdhani", "dir": "DOWN", "speed": 130.0, "route_type": "mainline"},
    {"id": "TR_12424", "num": "12424", "name": "Rajdhani Express", "class": "Rajdhani", "dir": "UP", "speed": 130.0, "route_type": "mainline"},
    {"id": "TR_22436", "num": "22436", "name": "Vande Bharat Express", "class": "Rajdhani", "dir": "DOWN", "speed": 130.0, "route_type": "mainline"},
    {"id": "TR_22435", "num": "22435", "name": "Vande Bharat Express", "class": "Rajdhani", "dir": "UP", "speed": 130.0, "route_type": "mainline"},

    # Tier 2: Express / Superfast (Priority 3 in solver)
    {"id": "TR_12397", "num": "12397", "name": "Mahabodhi Express", "class": "Express", "dir": "DOWN", "speed": 110.0, "route_type": "mainline"},
    {"id": "TR_12398", "num": "12398", "name": "Mahabodhi Express", "class": "Express", "dir": "UP", "speed": 110.0, "route_type": "mainline"},
    {"id": "TR_12801", "num": "12801", "name": "Purushottam Express", "class": "Express", "dir": "DOWN", "speed": 110.0, "route_type": "mainline"},
    {"id": "TR_12802", "num": "12802", "name": "Purushottam Express", "class": "Express", "dir": "UP", "speed": 110.0, "route_type": "mainline"},
    {"id": "TR_12565", "num": "12565", "name": "Bihar Sampark Kranti", "class": "Express", "dir": "DOWN", "speed": 110.0, "route_type": "mainline"},
    {"id": "TR_12566", "num": "12566", "name": "Bihar Sampark Kranti", "class": "Express", "dir": "UP", "speed": 110.0, "route_type": "mainline"},
    {"id": "TR_12553", "num": "12553", "name": "Vaishali Express", "class": "Express", "dir": "DOWN", "speed": 110.0, "route_type": "branch_mb"},
    {"id": "TR_12554", "num": "12554", "name": "Vaishali Express", "class": "Express", "dir": "UP", "speed": 110.0, "route_type": "branch_af"},

    # Tier 3: Passenger / MEMU (Priority 2 in solver)
    {"id": "TR_04183", "num": "04183", "name": "TDL-DLI Shuttle", "class": "Passenger", "dir": "UP", "speed": 90.0, "route_type": "sub_tdl_dli"},
    {"id": "TR_04184", "num": "04184", "name": "DLI-TDL Shuttle", "class": "Passenger", "dir": "DOWN", "speed": 90.0, "route_type": "sub_dli_tdl"},
    {"id": "TR_04159", "num": "04159", "name": "CNB-ETW MEMU", "class": "Passenger", "dir": "UP", "speed": 90.0, "route_type": "sub_cnb_etw"},
    {"id": "TR_04160", "num": "04160", "name": "ETW-CNB MEMU", "class": "Passenger", "dir": "DOWN", "speed": 90.0, "route_type": "sub_etw_cnb"},

    # Tier 4: Freight Rakes (Priority 1 in solver)
    {"id": "TR_BOXN_1", "num": "BOXN-8821", "name": "Thermal Coal Rake", "class": "Freight", "dir": "DOWN", "speed": 75.0, "route_type": "mainline"},
    {"id": "TR_BTPN_2", "num": "BTPN-4412", "name": "Petroleum Tanker", "class": "Freight", "dir": "UP", "speed": 75.0, "route_type": "mainline"},
    {"id": "TR_BCN_3",  "num": "BCN-9903",  "name": "Foodgrain Special", "class": "Freight", "dir": "DOWN", "speed": 75.0, "route_type": "mainline"},
    {"id": "TR_CONC_4", "num": "CONCOR-331", "name": "Container Freight", "class": "Freight", "dir": "UP", "speed": 80.0, "route_type": "mainline"},
]


def get_station_sequence(route_type: str, direction: str) -> List[str]:
    """Returns ordered sequence of stations for a given route and direction."""
    main_line = ["NDLS", "GZB", "ALJN", "HRS", "TDL", "FZD", "ETW", "PHD", "CNB"]
    
    if route_type == "mainline":
        seq = list(main_line)
    elif route_type == "branch_mb":
        seq = ["NDLS", "GZB", "MB"] if direction == "DOWN" else ["MB", "GZB", "NDLS"]
        return seq
    elif route_type == "branch_af":
        seq = ["CNB", "PHD", "ETW", "FZD", "TDL", "AF"] if direction == "UP" else ["AF", "TDL", "FZD", "ETW", "PHD", "CNB"]
        return seq
    elif route_type == "sub_tdl_dli":
        seq = ["TDL", "HRS", "ALJN", "GZB", "NDLS"]
    elif route_type == "sub_dli_tdl":
        seq = ["NDLS", "GZB", "ALJN", "HRS", "TDL"]
    elif route_type == "sub_cnb_etw":
        seq = ["CNB", "PHD", "ETW"]
    elif route_type == "sub_etw_cnb":
        seq = ["ETW", "PHD", "CNB"]
    else:
        seq = list(main_line)

    if direction == "UP" and route_type == "mainline":
        seq.reverse()

    return seq


