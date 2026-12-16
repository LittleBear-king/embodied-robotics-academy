import hashlib
import json
from fractions import Fraction as F
from math import isfinite

# Trial id, group, authored label, frozen reference forecast.
ROWS = (
    ("e1", "ordinary", 10, 12), ("e2", "ordinary", 20, 23),
    ("e3", "ordinary", 30, 32), ("h1", "change", 40, 45),
    ("h2", "change", 50, 54), ("h3", "change", 60, 66),
)
POLICY = {"case": "WM070-fictional-v1", "loss": "absolute",
          "min_improvement": [1, 2], "max_trial": 5, "no_group_regression": True}
LOCK = "9ac89529b1c81b20b3387fc36871eef2e65bcca14828d96f23c0f4f4272e031a"

def need(ok, reason):
    if not ok:
        raise ValueError(reason)

def digest(rows, policy):
    raw = json.dumps({"rows": sorted(rows), "policy": policy}, sort_keys=True,
                     separators=(",", ":"), ensure_ascii=True).encode("ascii")
    return hashlib.sha256(raw).hexdigest()

def pairs(rows, submitted):
    result = dict(submitted)
    need(len(result) == len(submitted), "duplicate")
    need(result.keys() == {key for key, _, _, _ in rows}, "support")
    need(all(type(v) is not float or isfinite(v) for v in result.values()), "nonfinite")
    need(all(type(v) is int for v in result.values()), "noninteger")
    return tuple((g, abs(y-b), abs(y-result[key])) for key, g, y, b in rows)

def decision(rows, policy, submitted):
    need(digest(rows, policy) == LOCK, "locked_manifest")
    p = pairs(rows, submitted)
    gain = F(sum(b-c for _, b, c in p), len(p))
    maxima = max(c for _, _, c in p)
    groups = {g: sum(b-c for k, b, c in p if k == g) for g, _, _ in p}
    reasons = tuple(reason for reason, fails in (
        ("gain", gain < F(*policy["min_improvement"])),
        ("group", policy["no_group_regression"] and min(groups.values()) < 0),
        ("trial", maxima > policy["max_trial"]),
    ) if fails)
    return gain, maxima, groups, reasons

def reject(fn, expected):
    try:
        fn()
    except ValueError as e:
        need(str(e) == expected, "wrong_rejection")
    else:
        raise ValueError("bad_accept")

def main():
    good = tuple(zip((r[0] for r in ROWS), (11, 23, 32, 44, 54, 65)))
    tempting = tuple(zip((r[0] for r in ROWS), (10, 20, 30, 44, 58, 65)))
    need(decision(ROWS, POLICY, good) == (F(1, 2), 5, {"ordinary": 1, "change": 2}, ()), "paper pass")
    need(decision(ROWS, POLICY, tempting) ==
         (F(5, 6), 8, {"ordinary": 7, "change": -2}, ("group", "trial")), "paper hold")
    need(decision(tuple(reversed(ROWS)), POLICY, tuple(reversed(good))) ==
         decision(ROWS, POLICY, good), "order")
    reject(lambda: decision(ROWS, POLICY, good[:-1]), "support")
    reject(lambda: decision(ROWS, POLICY, good + (good[0],)), "duplicate")
    reject(lambda: decision(ROWS, POLICY, good[:-1] + (("h3", float("nan")),)), "nonfinite")
    reject(lambda: decision(ROWS, POLICY, good[:-1] + (("h3", 65.0),)), "noninteger")
    reject(lambda: decision(ROWS, dict(POLICY, max_trial=8), tempting), "locked_manifest")
    changed = ROWS[:-1] + (("h3", "change", 61, 66),)
    reject(lambda: decision(changed, POLICY, good), "locked_manifest")
    print("fixture", LOCK)
    print("good restricted offline PASS: gain=1/2 worst=5; group sums 1,2")
    print("tempting HOLD: gain=5/6 worst=8; group sums 7,-2; group,trial")
    print("missing duplicate nonfinite noninteger policy/label changes rejected; no deployment")

if __name__ == "__main__":
    main()
