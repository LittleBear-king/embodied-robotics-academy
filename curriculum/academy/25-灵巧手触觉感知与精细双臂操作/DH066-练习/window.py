import json

import numpy as np


def must(ok, code):
    if not ok:
        raise RuntimeError(code)


def review(a, b):
    if a is None or b is None:
        return "UNKNOWN_SOURCE", None
    if a[3] != b[3]:
        return "UNKNOWN_EPOCH", None
    bounds = np.array([a[:2], b[:2]], dtype=np.int64)
    error = np.array([a[2], b[2]], dtype=np.int64)
    must((error >= 0).all() and (bounds[:, 0] < bounds[:, 1]).all(), "DOMAIN")
    l = int(np.max(bounds[:, 0] + error))
    r = int(np.min(bounds[:, 1] - error))
    n = max(0, r - l)
    if n == 0:
        return "NO_GUARANTEED_WINDOW", []
    return ("SUFFICIENT_PAPER_WINDOW" if n >= 2 else "INSUFFICIENT_PAPER_WINDOW"), [l, r]


cases = [
    ((0, 9, 1, "e2"), (4, 12, 1, "e2")),
    ((0, 8, 1, "e2"), (4, 12, 1, "e2")),
    ((0, 7, 1, "e2"), (4, 12, 1, "e2")),
    ((0, 5, 0, "e2"), (5, 8, 0, "e2")),
    ((0, 7, 2, "e2"), (5, 12, 1, "e2")),
    ((0, 9, 1, "e1"), (4, 12, 1, "e2")),
    ((0, 9, 1, "e2"), None),
]
expected = [
    ("SUFFICIENT_PAPER_WINDOW", [5, 8]),
    ("SUFFICIENT_PAPER_WINDOW", [5, 7]),
    ("INSUFFICIENT_PAPER_WINDOW", [5, 6]),
    ("NO_GUARANTEED_WINDOW", []),
    ("NO_GUARANTEED_WINDOW", []),
    ("UNKNOWN_EPOCH", None),
    ("UNKNOWN_SOURCE", None),
]
report = []
for (a, b), answer in zip(cases, expected):
    result = review(a, b)
    must(result == answer and review(b, a) == answer, "HAND_AND_SYMMETRY")
    if result[1] is not None:
        guaranteed = None
        for u in range(-a[2], a[2]+1):
            for v in range(-b[2], b[2]+1):
                current = set(range(a[0]+u, a[1]+u)) & set(range(b[0]+v, b[1]+v))
                guaranteed = current if guaranteed is None else guaranteed & current
        predicted = set(range(*result[1])) if result[1] else set()
        must(guaranteed == predicted, "INDEPENDENT_ENUMERATION")
    report.append(result)
print(json.dumps({"cases": report, "purpose": "synthetic evidence only; no signal or action"}, sort_keys=True))
