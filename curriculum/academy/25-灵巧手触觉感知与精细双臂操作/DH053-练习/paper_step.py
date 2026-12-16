from fractions import Fraction as F
from itertools import product
import json
import numpy as np


def require(ok, note):
    if not ok:
        raise RuntimeError(note)


def old(s, a, rule, perturb):
    seq = [F(s)]
    for u in perturb:
        e = seq[-1]
        seq.append((e - a * e if rule == "old" else e / (1 + a)) + u)
    return seq


def independent(s, a, rule, perturb):
    n = len(perturb)
    m = 1 - a if rule == "old" else 1 / (1 + a)
    r = np.arange(n + 1)[:, None]
    j = np.arange(n + 1)[None, :]
    kernels = np.where(j <= r, np.power(m, np.maximum(r - j, 0)), 0)
    return kernels @ np.array([s, *perturb], dtype=np.float64)


def category(m):
    return (m > 0) - (m < 0), (abs(m) > 1) - (abs(m) < 1)


def main():
    cases = 0
    for p, s, rule, u in product(
        (1, 2, 3, 4, 5, 7), (-4, 0, 4), ("old", "new"),
        product((-1, 0, 1), repeat=3),
    ):
        a = F(p, 2)
        e = old(s, a, rule, u)
        v = independent(s, float(a), rule, u)
        require(np.allclose(v, [float(q) for q in e], rtol=0, atol=1e-12),
                f"coordinate mismatch: {p}, {s}, {rule}, {u}")
        cases += 1

    u0 = (0, 0, 0)
    reference = old(4, F(3, 2), "old", u0)
    require(reference == [4, -2, 1, F(-1, 2)], "signed overshoot")
    require(old(-4, F(3, 2), "old", u0) == [-a for a in reference], "oddness")
    require(old(4, F(1), "old", u0) == [4, 0, 0, 0], "absorbing zero")
    require(old(4, F(2), "old", u0) == [4, -4, 4, -4], "critical point")
    require(old(0, F(5, 2), "old", u0) == [0] * 4, "zero cannot excite")
    require(old(4, F(3, 2), "new", u0) == [4, F(8, 5), F(16, 25), F(32, 125)],
            "implicit exact")
    require(old(0, F(3, 2), "old", (1, 1, 1))[-1] == F(3, 4), "alternating cancellation")
    require(old(0, F(3, 2), "old", (1, -1, 1))[-1] == F(7, 4), "finite sharp bound")
    require(old(0, F(2), "old", (1, -1, 1))[-1] == 3, "critical forced growth")
    require(category(1 - F(199, 100)) == (-1, -1)
            and category(1 - F(201, 100)) == (-1, 1), "threshold neighbors")
    print(json.dumps({"case_count": cases, "control_count": 10,
                      "fraction_vs_numpy": "pass", "evidence": "synthetic"}, sort_keys=True))


if __name__ == "__main__":
    main()
