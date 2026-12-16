from itertools import product

# Classroom labels A–D; truth about one paper seal, not about evidence access.
KEYS = "ABCD"
BASE = {"A": {1}, "B": {0}, "C": {0, 1}, "D": {0, 1}}

def worlds(domains, total=None):
    return [
        dict(zip(KEYS, row))
        for row in product(*(sorted(domains[k]) for k in KEYS))
        if total is None or sum(row) == total
    ]

def outcomes(rows, formula):
    if not rows:
        raise ValueError("contradictory premises")
    return sorted({int(bool(formula(w))) for w in rows})

def require(name, got, expected):
    if got != expected:
        raise AssertionError(f"{name}: {got!r} != {expected!r}")
    print(f"{name}: {got}")

loose = worlds(BASE)
tight = worlds(BASE, 2)
require("loose world count", len(loose), 4)
require("certified world count", len(tight), 2)
require("loose totals", sorted({sum(w.values()) for w in loose}), [1, 2, 3])
require("certified totals", sorted({sum(w.values()) for w in tight}), [2])
require("C unknown", outcomes(tight, lambda w: w["C"]), [0, 1])
require("D unknown", outcomes(tight, lambda w: w["D"]), [0, 1])
require("joint disjunction true", outcomes(tight, lambda w: w["C"] or w["D"]), [1])
require("joint conjunction false", outcomes(tight, lambda w: w["C"] and w["D"]), [0])
require("uncertified disjunction unknown", outcomes(loose, lambda w: w["C"] or w["D"]), [0, 1])
require("uncertified conjunction unknown", outcomes(loose, lambda w: w["C"] and w["D"]), [0, 1])
require("one typed clue resolves other", outcomes(worlds({**BASE, "C": {1}}, 2), lambda w: w["D"]), [0])
require("wrong closure yields conflict", len(worlds({**BASE, "C": {1}, "D": {1}}, 2)), 0)
try:
    outcomes(worlds(BASE, 4), lambda w: w["A"])
except ValueError:
    print("empty-world query: rejected")
else:
    raise AssertionError("contradiction was treated as a truth value")
