"""Synthetic three-lane comparison only; no actual fault, signals, limits or test instructions."""
from fractions import Fraction as F
from itertools import combinations, permutations


def residual(row, model_matches=True):
    if not model_matches or len(row) != 3 or any(v is None for v in row):
        return None
    y = tuple(map(F, row))
    center = sum(y) / 3
    return sum((r - center) ** 2 for r in y)


def pair_reference(row):
    return sum((F(a) - F(b)) ** 2 for a, b in combinations(row, 2)) / 3


def describe(value):
    if value is None:
        return "NO_COMPARABLE_RECORD"
    if value:
        return "ASYMMETRY_UNEXPLAINED"
    return "SYMMETRIC_IN_THIS_PROJECTION_ONLY"


def verify():
    symmetric = (12, 12, 12)
    common_drift = (15, 15, 15)
    # Two causal stories produce the exact same record, not merely the same statistic.
    candidate_state = tuple(a + b for a, b in zip(symmetric, (0, 3, 0), strict=True))
    unequal_mapping = tuple(a * b for a, b in zip(symmetric, (1, F(5, 4), 1), strict=True))
    assert candidate_state == unequal_mapping == (12, 15, 12)
    for row, expected in ((symmetric, 0), (common_drift, 0),
                          (candidate_state, 6), (unequal_mapping, 6)):
        for variant in permutations(row):
            assert residual(variant) == pair_reference(variant) == expected
    assert describe(residual((12, None, 12))) == "NO_COMPARABLE_RECORD"
    assert describe(residual(symmetric, model_matches=False)) == "NO_COMPARABLE_RECORD"
    assert describe(residual(candidate_state)) == "ASYMMETRY_UNEXPLAINED"
    assert describe(residual(symmetric)) == "SYMMETRIC_IN_THIS_PROJECTION_ONLY"
    print("PASS: exact independent residual, common shifts, permutations and indistinguishable synthetic causes")
    print("No winding diagnosis, acceptance, measurements, authority or real procedures.")


if __name__ == "__main__":
    verify()
