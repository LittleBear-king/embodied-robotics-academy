"""Finite proof checks for the static catalog in HM058."""
from fractions import Fraction
from itertools import product

DOMAIN = range(9)
WINDOWS = tuple((a, b) for a in DOMAIN for b in DOMAIN if a <= b)
ROWS = ((0, 4, 3, 1), (2, 6, 3, 2), (4, 7, 3, 1),
        (6, 8, 4, 3), (0, 2, 4, 3))


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def by_scan(a, b, mod, rem):
    return tuple(y for y in range(a, b + 1) if y % mod == rem)


def by_progression(a, b, mod, rem):
    return tuple(range(a + (rem - a) % mod, b + 1, mod))


def validate(weights, sets):
    if len(weights) != len(sets) or any(w < 0 for w in weights) or not sum(weights):
        raise ValueError("weight ledger missing, negative, or empty")


def classify(sets, weights):
    validate(weights, sets)
    mass = [0, 0, 0]
    for options, weight in zip(sets, weights):
        mass[min(2, len(options))] += weight
    return tuple(Fraction(value, sum(weights)) for value in mass)


def by_rows(sets, weights, target):
    validate(weights, sets)
    lower = upper = 0
    for options, weight in zip(sets, weights):
        if options and set(options) <= target:
            lower += weight
        if target.intersection(options):
            upper += weight
    return Fraction(lower, sum(weights)), Fraction(upper, sum(weights))


def by_choices(sets, weights, a, b):
    values = set()
    for choices in product(*(options or (None,) for options in sets)):
        tally = sum(weight for number, weight in zip(choices, weights)
                    if number is not None and a <= number <= b)
        values.add(Fraction(tally, sum(weights)))
    return values


def main():
    candidates = tuple(by_scan(*row) for row in ROWS)
    require(candidates == ((1, 4), (2, 5), (4, 7), (7,), ()), "paper rows")
    require(set(candidates[0]) & set(candidates[2]) == {4}, "overlap A/C")
    require(set(candidates[2]) & set(candidates[3]) == {7}, "overlap C/D")
    require(not (set(candidates[0]) & set(candidates[3])), "overlap not transitive")
    base, alternative = (4, 3, 2, 1, 2), (1, 1, 1, 8, 1)
    require(classify(candidates, base) == (Fraction(1, 6), Fraction(1, 12),
                                           Fraction(3, 4)), "base distribution")
    require(classify(candidates, alternative) == (Fraction(1, 12), Fraction(2, 3),
                                                  Fraction(1, 4)), "new weights")
    require(by_rows(candidates, base, {3}) == (0, 0), "hull hole")
    possible = by_choices(candidates, base, 4, 7)
    require(possible == {Fraction(k, 12) for k in (3, 6, 7, 10)}, "reachable mass")
    for bad in (base[:-1], (4, 3, 2, 1, -2), (0,) * 5):
        try:
            classify(candidates, bad)
        except ValueError:
            continue
        raise RuntimeError("accepted invalid weight ledger")
    scan_checks = mass_checks = 0
    for a, b in WINDOWS:
        for mod in range(1, 6):
            for rem in range(mod):
                require(by_scan(a, b, mod, rem) == by_progression(a, b, mod, rem),
                        ("scan", a, b, mod, rem))
                scan_checks += 1
        for weights in (base, alternative):
            target = set(range(a, b + 1))
            attainable = by_choices(candidates, weights, a, b)
            require(by_rows(candidates, weights, target) ==
                    (min(attainable), max(attainable)), ("bound", a, b, weights))
            mass_checks += 1
    print("PAPER no_candidate=1/6 unique=1/12 multiple=3/4")
    print("PAPER attainable_for_4_to_7=" + ",".join(map(str, sorted(possible))))
    print(f"PASS candidate_checks={scan_checks} target_bound_checks={mass_checks}")


if __name__ == "__main__":
    main()
