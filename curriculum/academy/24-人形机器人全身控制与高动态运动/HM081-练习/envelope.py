import json
from fractions import Fraction as F

import numpy as np


def require(ok, code):
    if not ok:
        raise RuntimeError(code)


break_x = [0, 1, 2, 4]
break_y = [8, 8, 5, 1]
speed = [0, 1, 2, 3, -1, -1, -1, 0]
demand = [3, 5, 4, 4, -5, -5, -5, 2]


def exact_envelope(v):
    for a, b, c, d in zip(break_x, break_x[1:], break_y, break_y[1:]):
        if a <= v <= b:
            return c + F(v - a, b - a) * (d - c)
    return None


def replay(raw_speed, raw_demand, clock_ok):
    if not clock_ok:
        return {"state": "UNKNOWN_EPOCH"}
    v, y = np.abs(raw_speed), np.abs(raw_demand)
    if np.any(v > break_x[-1]):
        return {"state": "UNKNOWN_DOMAIN"}
    peak_caps = np.interp(v, break_x, break_y, left=np.nan, right=np.nan)
    hand_caps = [exact_envelope(abs(z)) for z in raw_speed]
    require(np.allclose(peak_caps, np.array(hand_caps, float), rtol=0, atol=1e-10), "INTERPOLATION")
    over = np.flatnonzero(y > 4).tolist()
    duration_fail = [j for j in over if j >= 2 and all(i in over for i in (j-2, j-1, j))]
    return {"state": "CLASSROOM_AXES", "static_peak_fail": np.flatnonzero(y > 8).tolist(),
            "envelope_fail": np.flatnonzero(y > peak_caps).tolist(),
            "duration_fail": duration_fail, "caps": [str(q) for q in hand_caps]}


fixed = replay(speed, demand, True)
unknown = replay([5] + speed[1:], demand, True)
old = replay(speed, demand, False)
require(fixed["caps"] == ["8", "8", "5", "3", "8", "8", "8", "8"], "PAPER_INTERPOLATION")
require((fixed["static_peak_fail"], fixed["envelope_fail"], fixed["duration_fail"]) == ([], [3], [6]), "PAPER_LABELS")
require(unknown["state"] == "UNKNOWN_DOMAIN" and old["state"] == "UNKNOWN_EPOCH", "UNKNOWN_NOT_PASS")
print(json.dumps({"checked": fixed, "out_of_domain": unknown, "stale_epoch": old,
                  "scope": "no actuator and no controller"}, sort_keys=True))
