from fractions import Fraction as F
from itertools import product


def violating_window(cards, b, r):
    grouped = {}
    for at, work, _ in cards:
        if at < 0 or work <= 0:
            raise ValueError("bad card")
        grouped[at] = grouped.get(at, 0) + work
    rows = sorted(grouped.items())
    for i, (first, _) in enumerate(rows):
        total = 0
        for last, work in rows[i:]:
            total += work
            allowed = b + r * (last - first)
            if total > allowed:
                return first, last, total, allowed
    return None


def replay(cards, rate, opening):
    if rate <= 0 or opening < 0:
        raise ValueError("bad service")
    if len({key for _, _, key in cards}) != len(cards):
        raise ValueError("duplicate order")
    result = {}
    clock = F(opening)
    seen = 0
    peak = F(0)
    for at, work, key in sorted(cards, key=lambda row: (row[0], row[2])):
        if at < 0 or work <= 0:
            raise ValueError("bad card")
        remaining = max(0, clock - max(F(at), F(opening))) * rate if seen else 0
        peak = max(peak, remaining + work)
        start = max(clock, at)
        clock = start + F(work) / rate
        result[key] = (start, clock, clock - at)
        seen += 1
    return result, peak


def bounds(b, r, R, T):
    if R <= 0 or min(b, r, T) < 0:
        raise ValueError("bad contract")
    return (T + F(b) / R, b + r * T) if r <= R else None


def verdict(bound, deadline, observed=None, legal=True):
    if observed is not None and not legal:
        return "OUTSIDE_MODEL"
    if bound is not None and observed is not None and observed > bound:
        return "INCONSISTENT"
    if observed is not None and observed > deadline:
        return "VIOLATED"
    return "PROVED" if bound is not None and bound <= deadline else "UNPROVED"


def main():
    fixed = 0

    def eq(got, want):
        nonlocal fixed
        assert got == want, (got, want)
        fixed += 1

    def raises(fn):
        nonlocal fixed
        try:
            fn()
        except ValueError:
            fixed += 1
        else:
            raise AssertionError("missing rejection")

    burst = [(0, 6, 0), (0, 6, 1), (0, 6, 2), (0, 4, 3)]
    spread = [(0, 6, 0), (10, 6, 1), (20, 6, 2), (0, 4, 3)]
    eq(sum(w for _, w, _ in burst), sum(w for _, w, _ in spread))
    eq(replay(burst, 2, 3)[0][3], (12, 14, 14))
    eq(replay(spread, 2, 3)[0][3], (6, 8, 8))
    eq(max(v[1] for v in replay(spread, 2, 3)[0].values()), 23)
    eq(replay(burst[::-1], 2, 3), replay(burst, 2, 3))
    eq(replay(burst, 2, 3)[1], 22)
    eq(replay([(a+5, w, k) for a,w,k in burst], 2, 8)[0][3], (17, 19, 14))
    eq(replay([(a+5, w, k) for a,w,k in burst], 2, 3)[0][3], (14, 16, 11))
    eq(violating_window(burst, 22, F(3, 4)), None)
    eq(violating_window(burst, 21, F(3, 4)), (0, 0, 22, 21))
    eq(violating_window([(0, 6, 0), (10, 6, 1)], 6, 1), None)
    eq(violating_window([(9, 6, 0), (10, 6, 1)], 6, 1), (9, 10, 12, 7))
    eq(violating_window([], 6, 1), None)
    eq(bounds(22, F(3, 4), 2, 3), (14, F(97, 4)))
    eq(bounds(28, F(3, 4), 2, 3)[0], 17)
    eq(bounds(1, 1, 1, 4), (5, 5))
    eq(bounds(1, 2, 1, 4), None)
    eq(verdict(14, 14, 14), "PROVED")
    eq(verdict(14, 13, 14), "VIOLATED")
    eq(verdict(17, 16, 14), "UNPROVED")
    eq(verdict(14, 13, 15), "INCONSISTENT")
    eq(verdict(14, 13, 15, False), "OUTSIDE_MODEL")

    source = [(0, 4, 0), (10, 4, 1)]
    first = replay(source, 4, 10)[0]
    downstream = [(first[k][1], w, k) for _, w, k in source]
    eq(downstream, [(11, 4, 0), (12, 4, 1)])
    eq(violating_window(source, 4, F(2,5)), None)
    eq(violating_window(downstream, 4, F(2,5)), (11, 12, 8, F(22,5)))
    eq(violating_window(downstream, 4 + 9*F(2,5), F(2,5)), None)
    raises(lambda: bounds(6, 1, 0, 1))
    raises(lambda: replay([(0, 1, 0), (2, 1, 0)], 2, 0))
    raises(lambda: violating_window([(0, 0, 0)], 1, 1))

    legal_histories, checked = 0, 0
    for amounts in product(range(4), repeat=5):
        cards = [(at, 1, 4*at+i) for at, n in enumerate(amounts) for i in range(n)]
        if violating_window(cards, 3, F(1,2)) is not None:
            continue
        legal_histories += 1
        for opening in range(4):
            for rate in (F(1,2), F(3,2), F(2)):
                limit, backlog = bounds(3, F(1,2), rate, opening)
                observed, peak = replay(cards, rate, opening)
                assert peak <= backlog
                assert all(delay <= limit for start, end, delay in observed.values())
                checked += 1
    print(f"PASS: {fixed} fixed checks, {legal_histories} admitted histories, {checked} service comparisons")


if __name__ == "__main__":
    main()
