"""Exact overlap bounds for fictional classroom pattern cards."""
from fractions import Fraction as F
from itertools import combinations


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def bounds(n, a, b):
    require(n >= 0 and 0 <= a <= n and 0 <= b <= n, "impossible-margins")
    require(a + b > 0, "empty-union")
    lo, hi = max(0, a + b - n), min(a, b)
    return lo, hi, F(lo, a + b - lo), F(hi, a + b - hi)


def enumerate_cards(n, a, b):
    # enumerate original ordered pattern pairs, not the bound formula
    by_a = [frozenset(items) for items in combinations(range(n), a)]
    by_b = [frozenset(items) for items in combinations(range(n), b)]
    seen = {(len(x & y), F(len(x & y), len(x | y))) for x in by_a for y in by_b}
    common = {p for p, _ in seen}
    score = {v for _, v in seen}
    require(len(common) == max(common) - min(common) + 1, "missing-intermediate")
    return min(common), max(common), min(score), max(score)


def test():
    count = 0
    for n in range(1, 8):
        for a in range(n + 1):
            for b in range(n + 1):
                if a + b == 0:
                    continue
                require(bounds(n, a, b) == enumerate_cards(n, a, b), "mismatch")
                count += 1
    require(bounds(8, 5, 4) == (1, 4, F(1, 8), F(4, 5)), "paper-reference")
    cases = [(9, 10, 3, "impossible-margins"), (9, -1, 3, "impossible-margins"),
             (9, 0, 0, "empty-union")]
    for n, a, b, reason in cases:
        try:
            bounds(n, a, b)
        except ValueError as exc:
            require(str(exc) == reason, "different-error")
        else:
            raise RuntimeError("accepted inadmissible margins")
    print(f"fictional margin pairs: {count}; worked reference: 1; negative controls: {len(cases)}")


if __name__ == "__main__":
    test()
