from fractions import Fraction as F

def costs(q, r):
    if min(q, r) < 0:
        raise ValueError("invalid paper inputs")
    return 12 + 3*q + 2*r, 24 + q + 3*r

def gap(q, r):
    a, b = costs(q,r)
    return b-a

def check(label, got, expected):
    if got != expected:
        raise ValueError(f"{label}: {got!r} != {expected!r}")
    print(f"{label}: {got}")

check("base", costs(8,2), (40,38))
check("q-one-step", tuple(x-y for x,y in zip(costs(9,2),costs(8,2))), (3,1))
check("r-one-step", tuple(x-y for x,y in zip(costs(8,3),costs(8,2))), (2,3))
check("switch", gap(7,2), 0)
check("q-side-lower", gap(6,2), 2)
check("q-side-higher", gap(8,2), -2)
check("q-elasticity", F(3*8,40), F(3,5))
check("box-gap", (min(gap(q,r) for q in (6,9) for r in (1,3)),
                  max(gap(q,r) for q in (6,9) for r in (1,3))), (-5,3))
check("paired-gap", [gap(q,2*q-12) for q in (6,7,8,9)], [0,0,0,0])
try:
    costs(-1,2)
except ValueError:
    print("negative input rejected")
else:
    raise RuntimeError("negative input accepted")
