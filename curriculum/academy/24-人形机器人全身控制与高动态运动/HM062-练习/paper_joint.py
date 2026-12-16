"""Exact arithmetic for a static classroom paper-label tally."""
from collections import Counter
from fractions import Fraction as F
from itertools import combinations, product
from math import comb

SIGNS = ((1, 1), (1, -1), (-1, 1), (-1, -1))
SHALLOW = (2, 6, 0, 2)
DEEP = (2, 0, 6, 2)


def require(valid, reason):
    if not valid:
        raise RuntimeError(reason)


def paired(top, bottom):
    a, b = dict(top), dict(bottom)
    if len(a) != len(top) or len(b) != len(bottom) or a.keys() != b.keys():
        raise ValueError("invalid paper identity")
    counts = Counter((a[key], b[key]) for key in a)
    if not set(counts) <= set(SIGNS):
        raise ValueError("unknown paper mark")
    return tuple(counts[sign] for sign in SIGNS)


def by_cells(t):
    a, b, c, d = t
    if min(t) < 0 or not sum(t):
        raise ValueError("invalid counts")
    n = sum(t)
    x, y = F(a + b - c - d, n), F(a + c - b - d, n)
    xy = F(a + d - b - c, n)
    return x, y, xy, xy - x * y


def by_rows(t):
    cards = [pair for pair, size in zip(SIGNS, t) for _ in range(size)]
    n = len(cards)
    x = sum(F(a, n) for a, _ in cards)
    y = sum(F(b, n) for _, b in cards)
    xy = sum(F(a * b, n) for a, b in cards)
    cov = sum((a - x) * (b - y) / n for a, b in cards)
    return x, y, xy, cov


def black_bounds(n, r, c):
    if n <= 0 or not (0 <= r <= n and 0 <= c <= n):
        raise ValueError("invalid margins")
    return max(0, r + c - n), min(r, c)


def conditional(t):
    a, b, c, d = t
    return (F(a, a + b) if a+b else None,
            F(c, c + d) if c+d else None)


def main():
    require(by_cells((5, 1, 1, 5)) == (0, 0, F(2, 3), F(2, 3)), "paper A")
    require(by_cells((1, 5, 5, 1)) == (0, 0, F(-2, 3), F(-2, 3)), "paper B")
    require(by_cells((2, 1, 1, 0)) == (F(1, 2), F(1, 2), 0, F(-1, 4)),
            "unadjusted product is not covariance")
    require(conditional((3, 7, 0, 0)) == (F(3, 10), None), "empty group")
    layer_means = [conditional(t) for t in (SHALLOW, DEEP)]
    standardized = sum((a-b)/2 for a, b in layer_means)
    pooled = tuple(a+b for a, b in zip(SHALLOW, DEEP))
    a, b = conditional(pooled)
    within = sum(by_cells(t)[3]/8 for t in (SHALLOW, DEEP))
    # Sign-coded covariance is four times indicator covariance;
    # divide by 4 and apply the two half-weights.
    total = by_cells(pooled)[3]/4
    between = sum((F(t[0]+t[1], sum(t))-F(1, 2)) *
                  (F(t[0]+t[2], sum(t))-F(1, 2))/2 for t in (SHALLOW, DEEP))
    require((a-b, standardized, within, between, total) ==
            (F(-1, 5), F(1, 4), F(1, 25), F(-9, 100), F(-1, 20))
            and within + between == total, "conditional versus pooled")
    top = ((0, 1), (1, -1))
    require(paired(top, ((1, 1), (0, -1))) == (0, 1, 1, 0), "join by paper key")
    for invalid in (((0, 1),), ((0, 1), (0, -1))):
        try:
            paired(top, invalid)
        except ValueError:
            continue
        raise RuntimeError("accepted invalid paper identity")
    try:
        black_bounds(6, 7, 2)
    except ValueError:
        pass
    else:
        raise RuntimeError("accepted impossible margins")

    margins = tables = 0
    for n in range(1, 8):
        for r, c in product(range(n+1), repeat=2):
            lo, hi = black_bounds(n, r, c)
            empirical = Counter(sum(j < r for j in indices)
                                for indices in combinations(range(n), c))
            theory = {k: comb(r, k)*comb(n-r, c-k) for k in range(lo, hi+1)}
            require(empirical == theory and sum(theory.values()) == comb(n, c),
                    ("margin", n, r, c))
            margins += 1
    for table in product(range(7), repeat=4):
        if 1 <= sum(table) <= 6:
            require(by_cells(table) == by_rows(table), ("joint", table))
            tables += 1
    print("PAPER diagonal_A=2/3 diagonal_B=-2/3 pooled_gap=-1/5 standardized_gap=1/4")
    print("PAPER indicator_cov_within=1/25 between=-9/100 total=-1/20")
    print(f"PASS margin_checks={margins} joint_checks={tables}")


if __name__ == "__main__":
    main()
