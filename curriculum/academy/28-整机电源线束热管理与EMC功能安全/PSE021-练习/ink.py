"""Fictional printed-ribbon visual score, finite academic fixture only."""
from fractions import Fraction
import itertools
import json

# Each integer is a unitless point from a fictional gallery score.
LEGS = ((2, 3), (1, 2), (2, 2))


def convolution(terms):
    values = {0}
    for lo, hi in terms:
        values = {x + y for x in values for y in range(lo, hi + 1)}
    return values


def endpoint_range(terms):
    lo = sum(a for a, _ in terms)
    hi = sum(b for _, b in terms)
    return set(range(lo, hi + 1))


def bucket(values, cap):
    if max(values) <= cap:
        return "all-within"
    if min(values) > cap:
        return "none-within"
    return "mixed"


def main():
    outcomes = convolution(LEGS)
    if outcomes != {5, 6, 7} or endpoint_range(LEGS) != outcomes:
        raise RuntimeError("baseline")
    expected = {4: "none-within", 5: "mixed", 6: "mixed", 7: "all-within"}
    if {cap: bucket(outcomes, cap) for cap in expected} != expected:
        raise RuntimeError("budget")
    variants = tuple((lo, hi) for lo in range(4) for hi in range(lo, 4))
    for terms in itertools.product(variants, repeat=3):
        if convolution(terms) != endpoint_range(terms):
            raise RuntimeError(terms)
    # Same hidden paper label, two complementary scores.
    paired = {t + (3 - t) for t in range(4)}
    unpaired = convolution(((0, 3), (0, 3)))
    if paired != {3} or unpaired != set(range(7)):
        raise RuntimeError("paired label")
    report = {
        "budget_cases": expected,
        "outcomes": sorted(outcomes),
        "nominal_midpoint": str(Fraction(min(outcomes) + max(outcomes), 2)),
        "paired_label": sorted(paired),
        "unpaired_label": sorted(unpaired),
        "finite_crosscheck": 1000,
    }
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
