"""Invented voltage labels only: signed affine intervals, exact arithmetic."""
from fractions import Fraction as Q
from itertools import product


def check(ok, clue):
    if not ok:
        raise RuntimeError(clue)


def coefficients(terms, bounds):
    grouped = {key: Q(0) for key in bounds}
    for key, coefficient in terms:
        grouped[key] += coefficient
    return grouped


def interval(center, terms, bounds):
    low = high = center
    for key, weight in coefficients(terms, bounds).items():
        a, b = bounds[key]
        u, v = weight * a, weight * b
        low += min(u, v)
        high += max(u, v)
    return low, high


def brute(center, terms, bounds):
    labels = tuple(bounds)
    values = []
    for endpoint in product(*(bounds[k] for k in labels)):
        draw = dict(zip(labels, endpoint))
        val = center
        for key, weight in terms:
            val += weight * draw[key]
        values.append(val)
    return min(values), max(values)


def main():
    c = Q(1, 20)
    bounds = {"qa": (-Q(1, 20), Q(1, 20)),
              "qb": (-Q(1, 20), Q(1, 20)),
              "offset": (-Q(1, 10), Q(1, 5))}
    difference = (("qa", Q(1)), ("qb", -Q(1)),
                  ("offset", Q(1)), ("offset", -Q(1)))
    added = (("qa", Q(1)), ("qb", Q(1)),
             ("offset", Q(1)), ("offset", Q(1)))
    check(interval(c, difference, bounds) == brute(c, difference, bounds)
          == (-Q(1, 20), Q(3, 20)), "shared signed cancellation")
    check(interval(c, added, bounds) == brute(c, added, bounds)
          == (-Q(1, 4), Q(11, 20)), "shared signed amplification")
    independent = dict(bounds, offset_b=bounds["offset"])
    split = difference[:-1] + (("offset_b", -Q(1)),)
    check(interval(c, split, independent) == brute(c, split, independent)
          == (-Q(7, 20), Q(9, 20)), "same intervals, different constraints")
    check(interval(Q(0), (("offset", -Q(2)),), bounds)
          == (-Q(2, 5), Q(1, 5)), "negative weight swaps endpoints")
    check(interval(Q(0), (), {}) == brute(Q(0), (), {}) == (Q(0), Q(0)),
          "empty budget means exactly given center")
    count = 0
    options = [(Q(-1), Q(1)), (Q(0), Q(2)), (Q(-1), Q(-1)), (Q(0), Q(0))]
    for endpoints in product(options, repeat=3):
        cases = dict(zip("xyz", endpoints))
        for weights in product(range(-2, 3), repeat=4):
            terms = tuple(zip("xyxz", weights))
            check(interval(c, terms, cases) == brute(c, terms, cases), (terms, cases))
            count += 1
    print("exact endpoint comparisons:", count)
    print("manual difference, sum, split identities, signed bounds and empty budget: passed")


if __name__ == "__main__":
    main()
