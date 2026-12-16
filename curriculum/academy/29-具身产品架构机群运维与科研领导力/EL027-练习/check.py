"""Only toy values in a fictional paper anthology."""
from fractions import Fraction as F

BASE = {"story": 2, "picture": 3, "index": 5}
PATCH = {"picture": 4}
EXPECTED_GUESTS = {"A", "B", "C", "D"}

def combine(base, expected, changes):
    if base != expected:
        raise ValueError("wrong paper baseline")
    if not changes.keys() <= base.keys():
        raise ValueError("scope not declared")
    return base | changes

def ratio(known, cohort):
    return F(len(known & cohort), len(cohort))

def require(label, actual, wanted):
    if actual != wanted:
        raise AssertionError(f"{label}: {actual!r} != {wanted!r}")
    print(f"{label}: {actual}")

target = combine(BASE, BASE.copy(), PATCH)
require("one declared page changes", sorted(k for k in BASE if BASE[k] != target[k]), ["picture"])
require("baseline is unchanged", BASE, {"story": 2, "picture": 3, "index": 5})
require("new page does not specify whole", len(PATCH), 1)
require("complete result has three pages", len(target), 3)
require("page change affects total", (sum(BASE.values()), sum(target.values())), (10, 11))
require("identified target handouts",
        sorted(k for k, material in {"A": target, "B": BASE, "C": None}.items() if material == target), ["A"])
require("full target cohort includes unseen handouts", len(EXPECTED_GUESTS), 4)
require("verified target-based floor", ratio({"A"}, EXPECTED_GUESTS), F(1,4))
require("upper with old B fixed, C and D open", ratio({"A", "C", "D"}, EXPECTED_GUESTS), F(3,4))
for label, base, patch in [
    ("wrong baseline rejected", BASE | {"index": 6}, PATCH),
    ("undeclared page rejected", BASE, {"appendix": 1}),
]:
    try:
        combine(base, BASE, patch)
    except ValueError:
        print(label)
    else:
        raise AssertionError(f"{label}: accepted")
