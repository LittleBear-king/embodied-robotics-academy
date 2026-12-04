from dataclasses import dataclass, replace
from fractions import Fraction as F
from itertools import product


@dataclass(frozen=True)
class Model:
    initial: F
    rate_ppm: F
    drift_ppm_per_s: F
    validity_s: int
    limit_us: F
    era: str = "paper-era"
    mode: str = "bounded"


@dataclass(frozen=True)
class Anchor:
    first: F
    last: F
    era: str = "paper-era"


def check(model):
    if min(model.initial,model.rate_ppm,model.drift_ppm_per_s,model.validity_s,
           model.limit_us) < 0:
        raise ValueError("negative model input")


def bound(model, age):
    if age < 0:
        raise ValueError("negative age")
    return model.initial + model.rate_ppm * age + model.drift_ppm_per_s * age**2 / 2


def grid_horizon(model):
    check(model)
    if bound(model,0) > model.limit_us:
        return None
    lo,hi = 0,model.validity_s+1
    while hi-lo > 1:
        mid = (lo+hi)//2
        if bound(model,mid) <= model.limit_us:
            lo = mid
        else:
            hi = mid
    return lo


def assess(model,anchor,now,remaining_use=0,mode="bounded"):
    check(model)
    if remaining_use < 0:
        raise ValueError("negative use duration")
    if anchor is None:
        return "UNKNOWN_ANCHOR",None,None
    if anchor.first > anchor.last or now < anchor.last:
        raise ValueError("incompatible anchor window")
    if anchor.era != model.era or mode != model.mode:
        return "OUTSIDE_SCOPE",None,None
    age = F(now)-anchor.first+remaining_use
    if age > model.validity_s:
        return "MODEL_EXPIRED",age,None
    total = bound(model,age)
    status = "GUARANTEED" if total <= model.limit_us else "GUARANTEE_EXHAUSTED"
    return status,age,total


def main():
    fixed = 0

    def eq(got,want):
        nonlocal fixed
        assert got == want, (got,want)
        fixed += 1

    def invalid(fn,message):
        nonlocal fixed
        try:
            fn()
        except ValueError as err:
            assert str(err) == message, str(err)
            fixed += 1
        else:
            raise AssertionError("expected rejection")

    m = Model(F(3),F(1,2),F(1,100),30,F(15))
    a = Anchor(F(0),F(0))
    eq(bound(m,10),F(17,2))
    eq(bound(m,20),15)
    eq(bound(m,21),F(3141,200))
    eq(bound(m,26),F(969,50))
    eq(grid_horizon(m),20)
    eq(grid_horizon(replace(m,drift_ppm_per_s=F(0))),24)
    eq(grid_horizon(replace(m,validity_s=18)),18)
    eq(grid_horizon(replace(m,limit_us=F(2))),None)
    eq(grid_horizon(replace(m,limit_us=F(3))),0)
    eq(grid_horizon(replace(m,rate_ppm=F(0),drift_ppm_per_s=F(0),limit_us=F(3))),30)
    eq(grid_horizon(replace(m,rate_ppm=F(0))),30)
    eq(assess(m,a,20),("GUARANTEED",20,F(15)))
    eq(assess(m,a,21)[0],"GUARANTEE_EXHAUSTED")
    eq(assess(m,a,17,3)[0],"GUARANTEED")
    eq(assess(m,a,18,3)[0],"GUARANTEE_EXHAUSTED")
    eq(assess(m,a,19,F(3,2)),("GUARANTEE_EXHAUSTED",F(41,2),F(12281,800)))
    eq(grid_horizon(m)-6,14)
    eq(assess(m,a,6,20),("GUARANTEE_EXHAUSTED",26,F(969,50)))
    eq(assess(m,Anchor(F(0),F(2)),7)[1],7)
    eq(assess(m,a,31),("MODEL_EXPIRED",31,None))
    eq(assess(replace(m,validity_s=18),a,19),("MODEL_EXPIRED",19,None))
    eq(assess(m,None,8),("UNKNOWN_ANCHOR",None,None))
    eq(assess(m,replace(a,era="other"),8),("OUTSIDE_SCOPE",None,None))
    eq(assess(m,a,8,mode="unqualified"),("OUTSIDE_SCOPE",None,None))
    invalid(lambda: assess(m,Anchor(F(0),F(2)),1),"incompatible anchor window")
    invalid(lambda: assess(m,a,4,-1),"negative use duration")
    invalid(lambda: grid_horizon(replace(m,rate_ppm=F(-1))),"negative model input")

    cases = 0
    for init,rate,drift,valid,limit in product(range(5),(F(0),F(1,4),F(1,2),F(2)),
             (F(0),F(1,20),F(1,2)),(0,1,7,11),range(8)):
        fixture = Model(F(init),rate,drift,valid,F(limit))
        safe = []
        for t in range(valid+1):
            # Independently integrate an affine rate by averaging its
            # endpoint magnitudes in each unit-length synthetic half.
            cost = sum((rate+drift*F(2*i+1,2)) for i in range(t))
            if init+cost <= limit:
                safe.append(t)
        expected = max(safe) if safe else None
        assert grid_horizon(fixture) == expected,(fixture,expected)
        cases += 1
    print("SYNTHETIC ONLY; no actual clocks, devices, or network")
    print(f"horizon={grid_horizon(m)} s; remaining at detection t=6: {grid_horizon(m)-6} s")
    print(f"PASS: {fixed} fixed checks and {cases} holdover budget contrasts")


if __name__ == "__main__":
    main()
