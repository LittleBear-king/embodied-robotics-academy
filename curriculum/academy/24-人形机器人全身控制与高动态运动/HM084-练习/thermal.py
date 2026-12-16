"""Offline artificial two-node thermal ledger; no measured temperatures or limits."""
from fractions import Fraction as F
import numpy as np

DT = F(1, 2)
POWER = (4, 4, 4)
START = {"cold": (0, 0), "hot": (5, 3), "same_shell": (1, 3)}
EXPECTED = {
    "cold": ((0, 0), (1, 0), (F(7, 4), F(1, 8)), (F(75, 32), F(41, 128))),
    "hot": ((5, 3), (F(11, 2), F(49, 16)), (F(377, 64), F(813, 256)), (F(6361, 1024), F(13585, 4096))),
    "same_shell": ((1, 3), (F(5, 2), F(41, 16)), (F(225, 64), F(613, 256)), (F(4337, 1024), F(9769, 4096))),
}

def check(cond, label):
    if not cond:
        raise RuntimeError(label)

def exact(initial):
    a, b = map(F, initial)
    out = [(a, b)]
    for p in POWER:
        internal = a - b
        exhaust = b/2
        na = a + DT*(p - internal)/2
        nb = b + DT*(internal - exhaust)/4
        check(2*(na-a)+4*(nb-b) == DT*(p-exhaust), "thermal ledger")
        a, b = na, nb
        out.append((a, b))
    return tuple(out)

def matrix(initial):
    point = np.asarray(initial, float)
    M = np.array([[.75, .25], [.125, .8125]])
    out = [point]
    for p in POWER:
        point = M @ point + np.array([p/4, 0.])
        out.append(point)
    return np.vstack(out)

def budget(inner, ambient=20):
    actual = inner + ambient
    return max(F(0), F(1) - max(F(0), actual-23)/4)

def main():
    for label, start in START.items():
        ref = exact(start)
        num = matrix(start)
        check(ref == EXPECTED[label], "literal " + label)
        check(np.allclose(np.asarray(ref, float), num, atol=1e-12, rtol=0), "matrix " + label)
        q = tuple(budget(a) for a, _ in ref)
        q_num = np.clip(1.0 - np.maximum(num[:, 0]+20-23, 0)/4, 0, 1)
        check(np.allclose(np.array(q, float), q_num, atol=1e-12, rtol=0), "toy budget " + label)
        print(label + " states=" + ";".join(f"{a},{b}" for a,b in ref) +
              " permitted_fraction=" + ",".join(map(str, q)))
    check(budget(F(2), 20) == 1 and budget(F(2), 22) == F(3,4), "environment baseline")
    check(budget(F(8)) == 0, "lower saturation")
    print("checks=internal_flux_cancels,same_input_different_initial,same_shell_not_same_core,ambient_and_clip")

if __name__ == "__main__":
    main()
