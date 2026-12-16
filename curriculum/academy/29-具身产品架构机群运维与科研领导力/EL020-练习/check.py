"""A static classification of made-up museum label cards."""
from collections import Counter, defaultdict

ROSTER = {"A": "size", "B": "size", "C": "illustration"}
ROUND = 4
# exhibit, round, field, scheme, unit, value
ROWS = (
    ("A", 4, "width", "edge", "paper square", 2),
    ("A", 4, "width", "edge", "paper square", 2),
    ("B", 3, "width", "edge", "paper square", 3),
    ("C", 4, "drawing", "printed", "mark", 1),
    ("D", 4, "width", "edge", "paper square", 1),
)

def review(rows):
    accepted = defaultdict(set)
    reasons = Counter()
    for name, round_, field, scheme, unit, value in rows:
        if name not in ROSTER:
            reasons["outside catalogue"] += 1
        elif round_ != ROUND:
            reasons["wrong round"] += 1
        elif (field, scheme, unit) != (
            ("width", "edge", "paper square") if ROSTER[name] == "size"
            else ("drawing", "printed", "mark")
        ):
            reasons["wrong meaning"] += 1
        else:
            if value in accepted[name]:
                reasons["duplicate"] += 1
            accepted[name].add(value)
    width = {k: sorted(accepted[k]) for k in ROSTER if ROSTER[k] == "size"}
    definite = {k: v[0] for k, v in width.items() if len(v) == 1}
    return width, dict(reasons), definite

def check(label, observed, expected):
    if observed != expected:
        raise AssertionError(f"{label}: {observed!r} != {expected!r}")
    print(f"{label}: {observed}")

width, reasons, definite = review(ROWS)
check("width roster", sorted(width), ["A", "B"])
check("A definite", width["A"], [2])
check("B no admissible value", width["B"], [])
check("covered count", len(definite), 1)
check("required count", len(width), 2)
check("duplicate not counted twice", reasons["duplicate"], 1)
check("old observation not current", reasons["wrong round"], 1)
check("D remains out of catalogue", reasons["outside catalogue"], 1)
check("C has a different valid field", "C" in width, False)
check("wrong unit does not add coverage", review(ROWS + (("B", 4, "width", "edge", "cm", 5),))[2], {"A": 2})
check("wrong definition does not add coverage", review(ROWS + (("B", 4, "width", "diagonal", "paper square", 5),))[2], {"A": 2})
check("explicit zero is a value", review(ROWS + (("B", 4, "width", "edge", "paper square", 0),))[2], {"A": 2, "B": 0})
check("contradiction is not latest value", review(ROWS + (("A", 4, "width", "edge", "paper square", 3),))[0]["A"], [2, 3])
check("contradiction cannot support count", review(ROWS + (("A", 4, "width", "edge", "paper square", 3),))[2], {})
