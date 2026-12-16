"""Finite join of invented print handout cards; no external inputs."""
from dataclasses import dataclass, replace

@dataclass(frozen=True)
class Row:
    edition: str
    template: str
    audience: str
    sheet: str
    layout: str

ROWS = (
    Row("V1", "T1", "class", "P1", "L1"),
    Row("V1", "T1", "large", "P2", "L2"),
    Row("V2", "T2", "class", "P3", "L1"),
)
TEMPLATES = {"T1": "squared", "T2": "ruled"}
LAYOUTS = {"L1": 12, "L2": 18}

def candidates(rows, edition, audience=None):
    return tuple(r for r in rows if r.edition == edition and (audience is None or r.audience == audience))

def classify(found):
    if len(found) != 1:
        return "unlisted" if not found else "ambiguous"
    row = found[0]
    return (row.template, row.sheet, row.layout)

def joined(row):
    if row.template not in TEMPLATES or row.layout not in LAYOUTS:
        return "reference missing"
    return (TEMPLATES[row.template], LAYOUTS[row.layout])

def joint(row, seen):
    facts = (row.template, row.sheet, row.layout)
    return all(o is None or a == o for a, o in zip(facts, seen))

def check(label, actual, expected):
    if actual != expected:
        raise AssertionError(f"{label}: {actual!r} != {expected!r}")
    print(f"{label}: {actual}")

def resolve(edition, audience):
    return classify(candidates(ROWS, edition, audience))

check("edition alone is not unique", resolve("V1", None), "ambiguous")
check("V1 class", resolve("V1", "class"), ("T1", "P1", "L1"))
check("V1 large", resolve("V1", "large"), ("T1", "P2", "L2"))
check("V2 large not published", resolve("V2", "large"), "unlisted")
check("layout reuse does not identify version", sorted({r.edition for r in ROWS if r.layout == "L1"}), ["V1", "V2"])
check("T1 joined", joined(ROWS[0]), ("squared", 12))
check("T2 joined", joined(ROWS[2]), ("ruled", 12))
check("unknown table reference", joined(replace(ROWS[0], layout="L9")), "reference missing")
check("partial witness fits", joint(ROWS[0], ("T1", None, "L1")), True)
check("partial witness does not imply completeness", ("T1", None, "L1").count(None), 1)
check("mixed tuple not witnessed anywhere", any(joint(r, ("T1", "P3", "L1")) for r in ROWS), False)
check("conflicting full keys", classify(candidates(ROWS + (replace(ROWS[0], sheet="P9"),), "V1", "class")), "ambiguous")
