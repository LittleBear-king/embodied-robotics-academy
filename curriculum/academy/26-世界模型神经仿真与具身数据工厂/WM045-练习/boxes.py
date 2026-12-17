"""Fictional paper-card approximation with exact rational enclosures."""
from fractions import Fraction as F
from itertools import product

SAMPLES = (0, 1, 2)
PROFILE = (F(1), F(1, 2), F(1, 4))


def need(ok, message):
    if not ok:
        raise ValueError(message)


def validate(cards, budget):
    need(type(budget) is int and 0 <= budget <= len(cards), "invalid budget")
    seen = set()
    for name, center, weight in cards:
        need(type(name) is str and bool(name) and name not in seen, "invalid card identity")
        need(type(center) is int and center in SAMPLES, "invalid card center")
        need(type(weight) is int and -2 <= weight <= 2, "invalid card weight")
        seen.add(name)


def by_interval(cards, budget):
    validate(cards, budget)
    output = []
    for x in SAMPLES:
        kept = sum((w * PROFILE[abs(x-c)] for _, c, w in cards[:budget]), F(0))
        positive = sum((w * PROFILE[abs(x-c)] for _, c, w in cards[budget:] if w > 0), F(0))
        negative = sum((w * PROFILE[abs(x-c)] for _, c, w in cards[budget:] if w < 0), F(0))
        output.append((kept, kept + negative, kept + positive))
    return tuple(output)


def by_subsets(cards, budget):
    validate(cards, budget)
    # Compute individual vectors by a difference lookup, then enumerate omitted subsets.
    vectors = [tuple(F(w, 1 << abs(i-c)) for i in SAMPLES) for _, c, w in cards]
    base = tuple(sum(vectors[k][i] for k in range(budget)) for i in SAMPLES)
    candidates = []
    n = len(cards) - budget
    for bits in product((0, 1), repeat=n):
        candidates.append(tuple(base[i] + sum(bits[k] * vectors[budget+k][i]
                         for k in range(n)) for i in SAMPLES))
    return tuple((F(base[i]), min(row[i] for row in candidates), max(row[i] for row in candidates))
                 for i in SAMPLES)


def reject(cards, budget, expected):
    for f in (by_interval, by_subsets):
        try:
            f(cards, budget)
        except ValueError as exc:
            need(str(exc) == expected, "wrong diagnostic")
        else:
            raise RuntimeError("invalid ledger accepted")


def main():
    worked = (("card-A", 0, 2), ("card-B", 1, -2), ("card-C", 2, 1))
    for f in (by_interval, by_subsets):
        mid = f(worked, 1)
        need(mid[1] == (F(1), F(-1), F(3, 2)), "signed paper example")
        exact = f(worked, 3)
        need(all(p == lo == hi for p, lo, hi in exact), "full budget not exact")
        need(all(lo <= full[0] <= hi for (_, lo, hi), full in zip(mid, exact)),
             "true full sum outside bound")
        need(f(worked, 0)[1] == (F(0), F(-2), F(3, 2)), "zero budget")
        need(f(worked[::-1], 1) != mid, "priority order lost")
    reject(worked, -1, "invalid budget")
    reject(worked, True, "invalid budget")
    reject((worked[0], worked[0]), 0, "invalid card identity")
    reject((("x", 3, 1),), 0, "invalid card center")
    reject((("x", 0, 3),), 0, "invalid card weight")
    options = tuple(product(SAMPLES, (-2, -1, 0, 1, 2)))
    count = 0
    for values in product(options, repeat=3):
        cards = tuple((str(k), c, w) for k, (c, w) in enumerate(values))
        prev = None
        for budget in range(len(cards) + 1):
            result = by_interval(cards, budget)
            need(result == by_subsets(cards, budget), "dual paper paths disagree")
            if prev is not None:
                need(all(old_lo <= lo <= hi <= old_hi
                         for (_, old_lo, old_hi), (_, lo, hi) in zip(prev, result)),
                     "prefix refinement expanded the interval")
            prev = result
            count += 1
    print("finite_budget_cases", count)
    print("format_negatives", 5)
    print("worked_checks", 5)


if __name__ == "__main__":
    main()
