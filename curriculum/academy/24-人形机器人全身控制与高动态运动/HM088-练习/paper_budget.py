"""Two exact checks of fictitious printed-page classification tables."""
from itertools import product


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def inputs(r, s, c, d):
    if any(type(n) is not int or n < 0 for n in (r, s, c, d)):
        raise ValueError("margins must be nonnegative integers")
    if r + s != c + d:
        raise ValueError("unequal totals")


def parameter_tables(r, s, c, d):
    inputs(r, s, c, d)
    return [(t, r - t, c - t, s - c + t)
            for t in range(max(0, c - s), min(r, c) + 1)]


def box_tables(r, s, c, d):
    inputs(r, s, c, d)
    return [row for row in product(range(r + s + 1), repeat=4)
            if (row[0] + row[1], row[2] + row[3],
                row[0] + row[2], row[1] + row[3]) == (r, s, c, d)]


def cost(table, baseline):
    return sum(abs(a - b) for a, b in zip(table, baseline))


def median_choices(margins, baseline):
    r, s, c, _ = margins
    x, y, z, w = baseline
    _, p, q, _ = sorted((x, r - y, c - z, w + c - s))
    lo, hi = max(0, c - s), min(r, c)
    clamp = lambda n: max(lo, min(hi, n))
    return set(range(clamp(p), clamp(q) + 1))


def compare_sets(left, right):
    require(len(left) == len(set(left)), "duplicate parameter witness")
    require(len(right) == len(set(right)), "duplicate box witness")
    require(set(left) == set(right),
            f"set mismatch: {sorted(set(left) ^ set(right))}")


def expect_error(kind, fn, marker):
    try:
        fn()
    except kind as exc:
        require(marker in str(exc), f"wrong failure: {exc}")
        return
    raise RuntimeError(f"missing expected failure: {marker}")


def main():
    hand = [(1, 5, 4, 0), (2, 4, 3, 1), (3, 3, 2, 2),
            (4, 2, 1, 3), (5, 1, 0, 4)]
    margins = (6, 4, 5, 5)
    baseline = (4, 1, 2, 3)
    book = parameter_tables(*margins)
    compare_sets(book, box_tables(*margins))
    require(book == hand, "hand table differs")
    require([cost(t, baseline) for t in book] == [12, 8, 4, 2, 4],
            "hand costs differ")
    require(median_choices(margins, baseline) == {4}, "hand minimum differs")
    print("pages=10 feasible_t=1..5 witnesses=5 cost_min=2 cost_max=12 best_t=4")
    zero = (0, 0, 0, 0)
    baselines = (zero, baseline, (0, 2, 5, 1), (3, 0, 1, 6))
    sets = optima = 0
    for total in range(7):
        for r, c in product(range(total + 1), repeat=2):
            key = (r, total - r, c, total - c)
            ref = box_tables(*key)
            compare_sets(parameter_tables(*key), ref)
            sets += 1
            for old in baselines:
                scores = {t[0]: cost(t, old) for t in ref}
                best = min(scores.values())
                expected = {t for t, value in scores.items() if value == best}
                require(expected == median_choices(key, old), f"optima: {key}")
                require(max(scores.values()) ==
                        max(scores[min(scores)], scores[max(scores)]),
                        f"convex endpoints: {key}")
                delta = total - sum(old)
                for table in ref:
                    diffs = [v - b for v, b in zip(table, old)]
                    pos, neg = sum(max(0, v) for v in diffs), sum(max(0, -v) for v in diffs)
                    require((pos + neg, pos - neg) == (scores[table[0]], delta),
                            f"positive/negative ledger: {key}")
                optima += 1
    require((sets, optima) == (140, 560), "coverage totals")
    print(f"finite_margin_families={sets} independent_optimum_sets={optima}")
    expect_error(RuntimeError, lambda: compare_sets(book[:-1], hand), "set mismatch")
    expect_error(ValueError, lambda: parameter_tables(2, 1, 1, 1), "unequal totals")
    expect_error(ValueError, lambda: box_tables(-1, 2, 0, 1), "nonnegative integers")
    expect_error(ValueError, lambda: parameter_tables(True, 0, 1, 0), "nonnegative integers")
    require(parameter_tables(*zero) == [zero], "legal singleton zero")
    require(median_choices((1, 1, 1, 1), zero) == {0, 1}, "missing tied optimum")
    require(cost((1, 0, 0, 0), zero) == 1, "odd unequal-total case")
    print("negative_controls=7 closed_endpoint totals negative bool zero tie odd_cost")
    print("offline paper model only")


if __name__ == "__main__":
    main()
