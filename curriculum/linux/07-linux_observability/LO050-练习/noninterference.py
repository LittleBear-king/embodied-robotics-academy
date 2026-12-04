"""Fictional equivalence review and an observational ambiguity witness."""
import argparse
import json
from collections import Counter
from itertools import product

# (base value, base radius, candidate value, candidate radius, independent output)
CARDS = {
    "A": (100, 1, 103, 1, "same"),
    "B": (100, 1, 98, 1, "same"),
    "C": (100, 1, 100, 1, "different"),
    "D": (100, 1, 100, 1, "missing"),
    "E": (100, 1, 103, 4, "same"),
    "F": (100, 1, 110, 1, "same"),
}
LIMIT = 5


def classify(card):
    b, rb, c, rc, witness = card
    if min(rb, rc, b-rb, c-rc) < 0 or witness not in {"same", "different", "missing"}:
        raise ValueError("invalid synthetic evidence")
    lo, hi = c-rc-b-rb, c+rc-b+rb
    if witness == "different":
        return "violated-output", (lo, hi)
    if hi < -LIMIT or lo > LIMIT:
        return "violated-time", (lo, hi)
    if witness == "missing":
        return "undetermined-output", (lo, hi)
    if -LIMIT <= lo <= hi <= LIMIT:
        return "supported-in-scope", (lo, hi)
    return "undetermined-time", (lo, hi)


def projection(track, keys=(0, 2, 4, 6)):
    return tuple(track[i] for i in keys)


def require(test, label):
    if not test:
        raise SystemExit(label)


def report():
    results = {tag: classify(card) for tag, card in CARDS.items()}
    require(results == {
        "A": ("supported-in-scope", (1, 5)),
        "B": ("supported-in-scope", (-4, 0)),
        "C": ("violated-output", (-2, 2)),
        "D": ("undetermined-output", (-2, 2)),
        "E": ("undetermined-time", (-2, 8)),
        "F": ("violated-time", (8, 12)),
    }, "golden matrix")
    require(classify((100, 0, 90, 0, "same")) == ("violated-time", (-10,-10)),
            "symmetric limit check")
    baseline = (0,)*8
    alternate = (0,1,0,1,0,0,0,0)
    require(baseline != alternate and projection(baseline) == projection(alternate),
            "counterexample")
    require(projection(baseline,(1,3)) != projection(alternate,(1,3)),
            "independent witness")
    admitted = sum(projection(track) == projection(baseline) for track in product(range(2), repeat=8))
    require(admitted == 16, "hidden-world count")
    grid = 0
    for nominal, r1, r2 in product(range(91,110), range(3), range(3)):
        values = {t-u for t in range(nominal-r2,nominal+r2+1)
                  for u in range(100-r1,100+r1+1)}
        within = {x for x in values if abs(x) <= LIMIT}
        oracle = "supported-in-scope" if values == within else "violated-time" if not within else "undetermined-time"
        require(classify((100,r1,nominal,r2,"same")) == (oracle,(min(values),max(values))),
                "independent grid")
        grid += 1
    require(grid == 171, "grid size")
    outside = {"base_wall":100,"limited_wall":104,"extra_witness_wall":110}
    require(outside["extra_witness_wall"]-outside["base_wall"] == 10, "baseline arithmetic")
    return {"cases": results,"counts":dict(Counter(k for k,_ in results.values())),
            "scope_limit": LIMIT,"hidden_worlds":admitted,"grid":grid,
            "groups":8,"synthetic_external_wall":outside}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", action="store_true")
    if not parser.parse_args().report:
        parser.error("--report is required")
    print(json.dumps(report(), sort_keys=True, separators=(",", ":")))
