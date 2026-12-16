from fractions import Fraction
from itertools import combinations, product

SCORES = {"a": 1, "b": 2, "c": 5, "d": 8}
BLOCKS = (("a", "b"), ("c", "d"))
TARGET = frozenset({"b", "d"})

def contrast(treated):
    control = set(SCORES) - treated
    if len(treated) != 2 or len(control) != 2 or not treated <= set(SCORES):
        raise ValueError("invalid assignment")
    return Fraction(sum(SCORES[k] for k in treated) - sum(SCORES[k] for k in control), 2)

complete = [frozenset(pair) for pair in combinations(SCORES, 2)]
blocked = [frozenset(pair) for pair in product(*BLOCKS)]

def check(label, got, expected):
    if got != expected:
        raise ValueError(f"{label}: {got!r} != {expected!r}")
    print(f"{label}: {got}")

check("complete-size", len(complete), 6)
check("blocked-size", len(blocked), 4)
check("complete-counts", [sum(k in s for s in complete) for k in SCORES], [3, 3, 3, 3])
check("blocked-counts", [sum(k in s for s in blocked) for k in SCORES], [2, 2, 2, 2])
check("observed", contrast(TARGET), 2)
check("complete-null", sorted(contrast(s) for s in complete), [-5, -2, -1, 1, 2, 5])
check("blocked-null", sorted(contrast(s) for s in blocked), [-2, -1, 1, 2])
check("complete-tail", Fraction(sum(abs(contrast(s)) >= 2 for s in complete), len(complete)), Fraction(2, 3))
check("blocked-tail", Fraction(sum(abs(contrast(s)) >= 2 for s in blocked), len(blocked)), Fraction(1, 2))
try:
    contrast({"a", "z"})
except ValueError:
    print("foreign card rejected")
else:
    raise RuntimeError("foreign card accepted")
