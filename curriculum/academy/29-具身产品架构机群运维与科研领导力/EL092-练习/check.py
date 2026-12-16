"""Two independent interpretations of a finite paper-strip puzzle."""
from itertools import permutations, product

NODES = "ORFHC"
EDGES = {("O", "R"), ("O", "F"), ("R", "H"), ("F", "H"), ("H", "C")}


def rotate(x):
    return x[1:] + x[:1]


def flip(x):
    return x[::-1]


def legal(order):
    return sorted(order) == sorted(NODES) and all(order.index(a) < order.index(b) for a, b in EDGES)


def eligible_orders(prefix=""):
    if len(prefix) == len(NODES):
        return {prefix}
    return set().union(*(eligible_orders(prefix + name) for name in NODES if name not in prefix
                         and all(a in prefix for a, b in EDGES if b == name)))


def equal(actual, expected, label):
    if actual != expected:
        raise SystemExit(f"{label}: {actual!r} != {expected!r}")


independent_orders = eligible_orders()
equal({"".join(p) for p in permutations(NODES) if legal(p)}, independent_orders, "order comparisons")
equal(independent_orders, {"ORFHC", "OFRHC"}, "exact order set")
for invalid in ("ORCHF", "ORHC", "ORRHFC", "ORFCH"):
    equal(legal(invalid), False, f"invalid {invalid}")
print("valid acceptance orders:", " ".join(sorted(independent_orders)))

discriminating, bad_local = 0, 0
for x in product("ABC", repeat=3):
    a, b, c = x
    normal, reversed_order = flip(rotate(x)), rotate(flip(x))
    equal(normal, (a, c, b), f"normal {x}")
    equal(reversed_order, (b, a, c), f"reversed {x}")
    equal(normal == reversed_order, a == b == c, f"symmetry {x}")
    discriminating += normal != reversed_order
    # Wrong first table is identity; wrong second table swaps only final cells.
    wrong_middle = x
    wrong_final = wrong_middle[:1] + wrong_middle[1:][::-1]
    equal(wrong_final, normal, f"cancellation {x}")
    bad_local += wrong_middle != rotate(x)

equal(discriminating, 24, "distinguishable count")
equal(bad_local, 24, "bad middle count")
print("paper strings: 27; detects reversed order: 24; wrong middle hidden by cancellation: 24")
