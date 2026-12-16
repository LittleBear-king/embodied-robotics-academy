"""Fictional bookmark observation records at a fixed paper index."""
import itertools
import json
from fractions import Fraction


def options(row, h):
    kind, i = row
    if kind == "event":
        return (int(i > h),)
    if kind == "seen":
        return (1,) if i >= h else (0, 1)
    raise ValueError("undefined observation kind")


def enumerate_bounds(rows, h):
    worlds = [sum(bits) for bits in itertools.product(*(options(r, h) for r in rows))]
    return min(worlds), max(worlds)


def tally(rows, h):
    yes = unknown = 0
    for kind, i in rows:
        if (kind == "event" and i > h) or (kind == "seen" and i >= h):
            yes += 1
        elif kind == "seen" and i < h:
            unknown += 1
        elif kind != "event":
            raise ValueError("undefined observation kind")
    return yes, yes + unknown


def main():
    a = (("event", 2), ("seen", 4), ("seen", 1), ("seen", 3))
    b = (("event", 3), ("seen", 2), ("event", 5), ("seen", 1))
    fixtures = (
        ("cohort_a", a, (2, 3)),
        ("cohort_b", b, (1, 3)),
        ("exact_event", (("event", 3),), (0, 0)),
        ("exact_seen", (("seen", 3),), (1, 1)),
        ("unobserved", (("seen", 1), ("seen", 2)), (0, 2)),
        ("empty_counts_only", (), (0, 0)),
    )
    report = {}
    for key, rows, expected in fixtures:
        if enumerate_bounds(rows, 3) != expected or tally(rows, 3) != expected:
            raise RuntimeError(key)
        report[key] = expected
    variants = tuple(itertools.product(("event", "seen"), range(1, 6)))
    for rows in itertools.product(variants, repeat=3):
        if enumerate_bounds(rows, 3) != tally(rows, 3):
            raise RuntimeError(rows)
    al, ah = (Fraction(x, len(a)) for x in report["cohort_a"])
    bl, bh = (Fraction(x, len(b)) for x in report["cohort_b"])
    report["difference"] = (str(al - bh), str(ah - bl))
    if report["difference"] != ("-1/4", "1/2"):
        raise RuntimeError("difference")
    print(json.dumps({"cases": report, "finite_crosscheck": 1000}, sort_keys=True))


if __name__ == "__main__":
    main()
