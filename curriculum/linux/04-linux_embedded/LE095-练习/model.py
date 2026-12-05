import json
from pathlib import Path

NAMES = ("N0","N1")
PORTS = ("left","right")
UNITS = ("A","B","C")


def classify(pair):
    if type(pair) is not list or len(pair) != 2:
        raise ValueError("pair schema")
    details = []
    identities = []
    for row, expected in zip(pair, ("before","after")):
        if type(row) is not list or len(row) != 5:
            raise ValueError("row schema")
        name, port, unit, quality, era = row
        if (name not in NAMES or port not in PORTS or unit not in (None,*UNITS)
                or quality not in ("verified","weak","collision") or era not in ("before","after")):
            raise ValueError("field schema")
        if unit is None and quality != "weak":
            raise ValueError("witness schema")
        status = "stale" if era != expected else {
            "verified":"usable", "weak":"insufficient", "collision":"collision"
        }[quality]
        details.append(status)
        if status == "usable":
            identities.append(unit)
    if "collision" in details:
        relation = "conflict"
    elif len(identities) == 2:
        relation = "same-unit" if identities[0] == identities[1] else "different-unit"
    else:
        relation = "unknown"
    return {"identity":relation, "evidence":details, "same_name":pair[0][0] == pair[1][0],
            "same_port":pair[0][1] == pair[1][1], "session_continuity":"unproven",
            "permits_real_action":False}


if __name__ == "__main__":
    data = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
    print(json.dumps([classify(pair) for pair in data], sort_keys=True, indent=2))
