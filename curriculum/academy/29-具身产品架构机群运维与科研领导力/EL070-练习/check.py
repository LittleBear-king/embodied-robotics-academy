from fractions import Fraction as F

def review(field, n, yes, missing, threshold=F(1, 2)):
    if n < 1 or min(yes, missing) < 0 or yes + missing > n:
        raise ValueError("invalid tally")
    if field != "repeats" or n != 12:
        return "out-of-scope", None
    lo, hi = F(yes, n), F(yes + missing, n)
    status = "supported" if lo >= threshold else "contradicted" if hi < threshold else "undetermined"
    return status, (lo, hi)

cases = [
    (("repeats", 12, 4, 2), ("undetermined", (F(1, 3), F(1, 2)))),
    (("repeats", 12, 4, 1), ("contradicted", (F(1, 3), F(5, 12)))),
    (("repeats", 12, 5, 1), ("undetermined", (F(5, 12), F(1, 2)))),
    (("repeats", 12, 6, 0), ("supported", (F(1, 2), F(1, 2)))),
    (("repeats", 12, 4, 2, F(1, 3)), ("supported", (F(1, 3), F(1, 2)))),
    (("likes", 12, 9, 0), ("out-of-scope", None)),
    (("repeats", 10, 4, 0), ("out-of-scope", None)),
    (("repeats", 12, 0, 12), ("undetermined", (F(0), F(1)))),
]
for index, (data, expected) in enumerate(cases, 1):
    actual = review(*data)
    if actual != expected:
        raise RuntimeError((data, actual, expected))
    band = "-" if actual[1] is None else ",".join(map(str, actual[1]))
    print(index, actual[0], band)
try:
    review("repeats", 12, 11, 2)
except ValueError:
    print("9 invalid tally rejected")
else:
    raise RuntimeError("invalid tally accepted")
