from itertools import permutations
from fractions import Fraction

VALUES = {"": 2, "a": 4, "b": 3, "c": 3, "ab": 8, "ac": 5, "bc": 4, "abc": 9}

def total_at(items, scores=VALUES):
    return scores.get("".join(sorted(items)))

def delta(items, component, scores=VALUES):
    if component in items:
        raise ValueError("component already present")
    before = total_at(items, scores)
    after = total_at(items + component, scores)
    return None if before is None or after is None else after - before

def check(label, got, expected):
    if got != expected:
        raise ValueError(f"{label}: {got!r} != {expected!r}")
    print(f"{label}: {got}")

check("standalone", [delta("", j) for j in "abc"], [2, 1, 1])
check("full-background", [delta("bc", "a"), delta("ac", "b"), delta("ab", "c")], [5, 4, 1])
check("interaction-a-b", delta("b", "a") - delta("", "a"), 3)
check("all-minus-empty", total_at("abc") - total_at(""), 7)
check("misleading-sum-of-full-drops", sum(delta("abc".replace(j, ""), j) for j in "abc"), 10)
paths = {}
for order in permutations("abc"):
    prefix = ""
    path = {}
    for j in order:
        path[j] = delta(prefix, j)
        prefix += j
    paths[order] = path
check("all-path-totals", sorted({sum(p.values()) for p in paths.values()}), [7])
check("path-average", [Fraction(sum(p[j] for p in paths.values()), len(paths)) for j in "abc"],
      [Fraction(7, 2), Fraction(5, 2), Fraction(1)])
check("missing-bridge", delta("b", "a", {k: v for k, v in VALUES.items() if k != "ab"}), None)
try:
    delta("ab", "a")
except ValueError:
    print("duplicate component rejected")
else:
    raise RuntimeError("duplicate component accepted")
