import json
from fractions import Fraction as F

import numpy as np
from scipy.optimize import linprog


def check(ok, reason):
    if not ok:
        raise RuntimeError(reason)


TOGETHER = [(0, 0, 0), (1, 1, 4), (1, 1, 4)]
NAMES = {
    "coincident": (TOGETHER, True, [0, 4]),
    "supply_only": (TOGETHER + [(1, 0, 4), (0, 1, 0)], True, [4, 4]),
    "scheduler_only": (TOGETHER + [(1, 0, 0), (0, 1, 4)], True, [0, 0]),
    "both": (TOGETHER + [(1, 0, 2), (0, 1, 2)], True, [2, 2]),
    "lost_epoch": (TOGETHER + [(1, 0, 4)], False, None),
    "broken_linear_contract": (TOGETHER + [(1, 0, 0), (0, 1, 0)], True, []),
}


def exact(rows):
    x = next((F(y) for a, b, y in rows if a and b), None)
    check(x is not None, "FIXED_TOTAL")
    lo, hi = F(0), x
    for a, b, y in rows:
        slope, intercept = F(a - b), F(b) * x
        if slope == 0:
            if intercept != y:
                return []
            continue
        h = (F(y) - intercept) / slope
        lo, hi = max(lo, h), min(hi, h)
    return [lo, hi] if lo <= hi else []


def bounds(rows):
    m = np.array(rows, dtype=float)
    kwargs = dict(A_eq=m[:, :2], b_eq=m[:, 2], method="highs")
    low = linprog([1., 0.], **kwargs)
    high = linprog([-1., 0.], **kwargs)
    if low.status == 2 and high.status == 2:
        return []
    check(low.success and high.success, "LP_VALID_RESULTS")
    return [low.fun, -high.fun]


out = {}
for label, (rows, identity, expected) in NAMES.items():
    if not identity:
        check(expected is None, "UNKNOWN_EXPECTED")
        out[label] = {"source_interval": None, "reason": "EPOCH_NOT_COMPARABLE"}
        continue
    hand, tool = exact(rows), bounds(rows)
    check(hand == expected and len(tool) == len(hand) and
          np.allclose(tool, [float(q) for q in hand], rtol=0., atol=1e-8), "DUAL_AUDIT")
    result = [int(q) for q in hand]
    out[label] = {"source_interval": result, "reason": "MODEL_CONDITIONED" if result else "MODEL_CONFLICT"}
print(json.dumps(out, sort_keys=True))
