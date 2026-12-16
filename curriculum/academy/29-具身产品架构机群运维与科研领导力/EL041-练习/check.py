from fractions import Fraction

PAIRS = (
    ("pine", 8, (5, 5)),
    ("lotus", 6, (5, 5)),
    ("maple", 5, (5, 5)),
    ("reed", 7, (6, 8)),
)

def bound(rows):
    if not rows:
        return None
    labels = set()
    low = high = 0
    for label, a, (b_lo, b_hi) in rows:
        if label in labels or not 0 <= b_lo <= b_hi or a < 0:
            raise ValueError("invalid pair")
        labels.add(label)
        low += a - b_hi
        high += a - b_lo
    return Fraction(low, len(rows)), Fraction(high, len(rows))

def verdict(limits, margin):
    if limits is None:
        return "not-evaluable"
    low, high = limits
    return "contradicted" if high < margin else "meets" if low >= margin else "unresolved"

def check(label, got, expected):
    if got != expected:
        raise ValueError(f"{label}: {got!r} != {expected!r}")
    print(f"{label}: {got}")

bounds = bound(PAIRS)
check("all-pairs", bounds, (Fraction(3, 4), Fraction(5, 4)))
check("one-mark", verdict(bounds, 1), "unresolved")
check("two-marks", verdict(bounds, 2), "contradicted")
check("half-mark", verdict(bounds, Fraction(1, 2)), "meets")
check("lower-bound-inclusive", verdict(bounds, Fraction(3, 4)), "meets")
check("empty", verdict(bound(()), 1), "not-evaluable")
check("paired-order", bound(PAIRS[::-1]), bounds)
check("not-complete-case", bound(PAIRS[:-1]), (Fraction(4, 3), Fraction(4, 3)))
for invalid in ((PAIRS[0], PAIRS[0]), (("bad", 1, (3, 2)),)):
    try:
        bound(invalid)
    except ValueError:
        print("invalid pair rejected")
    else:
        raise RuntimeError("invalid pair accepted")
