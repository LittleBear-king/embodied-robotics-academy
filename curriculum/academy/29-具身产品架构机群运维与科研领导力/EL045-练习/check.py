from fractions import Fraction

A = {"brief": (2,), "long": (7, 8, 9)}
B = {"brief": (2, 3, 4), "long": (9,)}

def avg(values):
    return Fraction(sum(values), len(values)) if values else None

def pooled(groups):
    return avg(tuple(x for values in groups.values() for x in values))

def standardized(groups, weights):
    if any(k not in groups or not groups[k] for k, w in weights.items() if w > 0):
        return None
    if any(w < 0 for w in weights.values()) or sum(weights.values()) != 1:
        raise ValueError("invalid weight vector")
    return sum(w * avg(groups[k]) for k, w in weights.items() if w > 0)

def check(label, got, expected):
    if got != expected:
        raise ValueError(f"{label}: expected {expected!r}, got {got!r}")
    print(f"{label}: {got}")

equal = {"brief": Fraction(1, 2), "long": Fraction(1, 2)}
mostly_brief = {"brief": Fraction(3, 4), "long": Fraction(1, 4)}
check("pooled-A", pooled(A), Fraction(13, 2))
check("pooled-B", pooled(B), Fraction(9, 2))
check("equal-A", standardized(A, equal), Fraction(5))
check("equal-B", standardized(B, equal), Fraction(6))
check("same-strata-contrast", standardized(B, equal) - standardized(A, equal), 1)
check("mostly-brief-A", standardized(A, mostly_brief), Fraction(7, 2))
check("mostly-brief-B", standardized(B, mostly_brief), Fraction(9, 2))
check("missing-positive-weight", standardized({"brief": (2,)}, equal), None)
check("missing-zero-weight", standardized({"brief": (2,)}, {"brief": 1, "long": 0}), 2)
try:
    standardized(A, {"brief": Fraction(3, 2), "long": Fraction(-1, 2)})
except ValueError:
    print("negative weight rejected")
else:
    raise RuntimeError("negative weight accepted")
