from fractions import Fraction as F

def total(n):
    if n < 0:
        raise ValueError("invalid paper count")
    return 0 if n == 0 else 12 + 4*n + 5*((n-1)//3)

def net(n):
    return 7*n - total(n)

def check(label, actual, expected):
    if actual != expected:
        raise ValueError(f"{label}: {actual!r} != {expected!r}")
    print(f"{label}: {actual}")

check("none-started", total(0), 0)
check("single", total(1), 16)
check("three", total(3), 24)
check("three-average", F(total(3),3), 8)
check("fourth-marginal", total(4)-total(3), 9)
check("fifth-marginal", total(5)-total(4), 4)
check("four-not-scaling-single", total(4), 33)
check("break-recross", [net(n) for n in (5,6,7,8)], [-2,1,-1,2])
check("aggregate-beyond-two", [total(n) for n in (6,7,8)], [41,50,54])
try:
    total(-1)
except ValueError:
    print("negative count rejected")
else:
    raise RuntimeError("negative count accepted")
