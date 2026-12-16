from fractions import Fraction

RANGE = (Fraction(-1), Fraction(1))
BOUNDS = {
    "near": (Fraction(-1, 2), Fraction(1, 2)),
    "boundary": (Fraction(-1), Fraction(1)),
    "partial": (Fraction(-1, 2), Fraction(3, 2)),
    "outside": (Fraction(3, 2), Fraction(2)),
    "left": (Fraction(-2), Fraction(-1)),
    "wide": (Fraction(-2), Fraction(2)),
}

def state(bounds, target=RANGE):
    if bounds is None:
        return "unavailable"
    lo, hi = bounds
    low_margin, high_margin = target
    if lo > hi or low_margin > high_margin:
        raise ValueError("inverted")
    if low_margin <= lo and hi <= high_margin:
        return "within"
    if hi < low_margin or lo > high_margin:
        return "outside"
    return "unresolved"

def mean_bounds(bounds):
    return tuple(sum(b[i] for b in bounds) / len(bounds) for i in range(2))

def check(label, actual, expected):
    if actual != expected:
        raise ValueError(f"{label}: {actual!r} != {expected!r}")
    print(f"{label}: {actual}")

for label, expected in zip(BOUNDS, ("within", "within", "unresolved", "outside", "unresolved", "unresolved")):
    check(label, state(BOUNDS[label]), expected)
check("missing", state(None), "unavailable")
cancel = ((Fraction(-2), Fraction(-2)), (Fraction(2), Fraction(2)))
check("cancelling-mean", state(mean_bounds(cancel)), "within")
check("cancelling-individuals", [state(x) for x in cancel], ["outside", "outside"])
try:
    state((Fraction(2), Fraction(1)))
except ValueError:
    print("inverted rejected")
else:
    raise RuntimeError("inverted accepted")
