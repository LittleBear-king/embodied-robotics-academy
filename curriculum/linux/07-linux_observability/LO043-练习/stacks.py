"""Static fictional frame identities and sampling evidence."""
import argparse
import json
from collections import Counter
from itertools import product

CARDS = (
    ("a", 3, "complete", ("root", "loop", "alpha:step")),
    ("b", 2, "complete", ("root", "vision", "beta:step")),
    ("c", 1, "complete", ("root", "loop", "loop", "alpha:step")),
    ("d", 2, "complete", ("root", "loop")),
    ("e", 1, "partial-leaf", ("alpha:step",)),
    ("f", 2, "unknown-leaf", ()),
    ("g", 3, "missing", ()),
)


def ledger(cards):
    if len({card[0] for card in cards}) != len(cards):
        raise ValueError("duplicate ticket")
    buckets, self_mass, inclusive = Counter(), Counter(), Counter()
    for _, weight, state, path in cards:
        if weight <= 0 or state not in {"complete", "partial-leaf", "unknown-leaf", "missing"}:
            raise ValueError("invalid evidence")
        if ((state == "complete" and not path)
                or (state == "partial-leaf" and len(path) != 1)
                or (state in {"unknown-leaf", "missing"} and path)):
            raise ValueError("path/evidence mismatch")
        buckets[state] += weight
        if state in {"complete", "partial-leaf"}:
            self_mass[path[-1]] += weight
        if state == "complete":
            inclusive.update({frame: weight for frame in set(path)})
    return {"weight": sum(buckets.values()), "classes": dict(buckets),
            "self": dict(self_mass), "complete_inclusive": dict(inclusive)}


def require(test, label):
    if not test:
        raise SystemExit(label)


def report():
    r = ledger(CARDS)
    require(r["weight"] == 14 and r["classes"] ==
            {"complete": 8, "partial-leaf": 1, "unknown-leaf": 2, "missing": 3}, "mass")
    require(r["self"] == {"alpha:step": 5, "beta:step": 2, "loop": 2}, "leaf identities")
    require(r["complete_inclusive"] == {"alpha:step": 4, "beta:step": 2,
                                        "loop": 6, "root": 8, "vision": 2}, "inclusive")
    require(ledger(tuple(reversed(CARDS))) == r, "row order")
    for broken in (CARDS + (CARDS[0],), (("x", 1, "unknown-leaf", ("root",)),)):
        try:
            ledger(broken)
        except ValueError:
            pass
        else:
            raise SystemExit("bad ledger accepted")
    lattice = 0
    for size in range(1, 5):
        for frames in product(("x", "y", "z"), repeat=size):
            for weight in (1, 2):
                row = ledger((("one", weight, "complete", frames),))
                expected = {f: weight for f in ("x", "y", "z") if frames.count(f) > 0}
                require(row["complete_inclusive"] == expected, "membership grid")
                require(row["self"] == {frames[size - 1]: weight}, "leaf grid")
                lattice += 1
    require(lattice == 240, "grid population")
    # Independent wall-clock book, not derived from sampled weight.
    wall = (100, 102, 109)
    cost = {"leaf_minus_base": wall[1] - wall[0],
            "full_minus_base": wall[2] - wall[0],
            "full_minus_leaf": wall[2] - wall[1]}
    require(cost == {"leaf_minus_base": 2, "full_minus_base": 9, "full_minus_leaf": 7},
            "cost")
    r.update({"grid": lattice, "groups": 7, "external_cost": cost})
    return r


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", action="store_true")
    if not parser.parse_args().report:
        parser.error("--report is required")
    print(json.dumps(report(), sort_keys=True, separators=(",", ":")))
