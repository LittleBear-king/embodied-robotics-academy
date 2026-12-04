from dataclasses import dataclass, replace
from fractions import Fraction as F
from itertools import product


@dataclass(frozen=True)
class Estimate:
    scope: str
    anchor: str
    forward: F
    reverse: F

    @property
    def mean(self):
        return (self.forward + self.reverse) / 2

    @property
    def symmetric(self):
        return (self.forward - self.reverse) / 2


def observe(df, dr, theta, start=1000, dwell=50):
    if min(df, dr, dwell) < 0:
        raise ValueError("negative synthetic duration")
    return tuple(map(F, (start, start+df+theta, start+df+dwell+theta, start+df+dwell+dr)))


def summarize(row, scope="path-alpha", anchor="phase-group-1"):
    t1, t2, t3, t4 = map(F, row)
    if t3 < t2 or t4 < t1:
        raise ValueError("reversed local chronology")
    e = Estimate(scope, anchor, t2 - t1, t4 - t3)
    if e.mean < 0:
        raise ValueError("negative path sum")
    return e


def mirrored(a, b, same_phase=None, strict_mirror=None):
    if (same_phase is not True or strict_mirror is not True
            or a.anchor != b.anchor or a.scope == b.scope):
        return None
    if a.mean != b.mean:
        raise ValueError("mirror claim contradicts path sum")
    return (a.symmetric + b.symmetric)/2, (a.symmetric - b.symmetric)/2


def phase_bound(e, evidence=None):
    if evidence is None:
        return None
    scope, anchor, lo, hi = evidence
    if (scope, anchor) != (e.scope, e.anchor):
        return None
    if lo > hi:
        raise ValueError("reversed direction-difference bound")
    total = 2 * e.mean
    lo, hi = max(lo, -total), min(hi, total)
    if lo > hi:
        raise ValueError("direction bound contradicts path sum")
    return e.symmetric - F(hi,2), e.symmetric - F(lo,2)


def assess(interval, budget):
    if interval is None:
        return "UNKNOWN"
    lo, hi = interval
    if -budget <= lo <= hi <= budget:
        return "WITHIN"
    if hi < -budget or lo > budget:
        return "OUTSIDE"
    return "STRADDLES"


def main():
    fixed = 0
    def eq(got, want):
        nonlocal fixed
        assert got == want, (got, want)
        fixed += 1

    def invalid(fn, message):
        nonlocal fixed
        try:
            fn()
        except ValueError as err:
            assert str(err) == message, str(err)
            fixed += 1
        else:
            raise AssertionError("expected rejection")

    base = summarize(observe(100,100,20))
    unequal = summarize(observe(140,60,20))
    common = summarize(observe(130,130,20))
    eq((base.forward, base.reverse, base.mean, base.symmetric), (120,80,100,20))
    eq((unequal.forward, unequal.reverse, unequal.mean, unequal.symmetric), (160,40,100,60))
    eq((common.forward, common.reverse, common.mean, common.symmetric), (150,110,130,20))
    eq(observe(140,60,20), observe(100,100,60))
    eq([(g.mean,g.symmetric) for g in map(summarize,[observe(100,100,20),
                                                    observe(140,60,20)])],
       [(g.mean,g.symmetric) for g in map(summarize,[observe(100,100,20),
                                                    observe(100,100,60)])])
    eq(summarize(observe(80,120,20)).symmetric, 0)
    mirror = summarize(observe(60,140,20), "path-beta")
    eq(mirror.symmetric, -20)
    eq(mirrored(unequal,mirror,True,True), (20,40))
    eq(mirrored(unequal,mirror,True,None), None)
    eq(mirrored(unequal,replace(mirror,anchor="phase-group-2"),True,True), None)
    eq(mirrored(unequal,replace(mirror,scope="path-alpha"),True,True), None)
    changed_phase = summarize(observe(60,140,30), "path-beta")
    changed_mirror = summarize(observe(70,130,20), "path-beta")
    eq((changed_phase.mean, changed_phase.symmetric), (changed_mirror.mean,changed_mirror.symmetric))
    eq(mirrored(unequal,changed_phase,False,True), None)
    eq(mirrored(unequal,changed_mirror,True,False), None)
    invalid(lambda: mirrored(unequal,summarize(observe(60,145,20),"path-beta"),True,True),
            "mirror claim contradicts path sum")
    steady = [summarize(observe(140+i,60+i,20)) for i in (0,10,30)]
    eq([e.symmetric for e in steady], [60]*3)
    eq(min(steady,key=lambda e:e.mean).symmetric, 60)
    low = [summarize(observe(*d,20)) for d in [(120,80),(105,105),(110,110)]]
    eq((min(low,key=lambda e:e.mean).symmetric, low[1].symmetric), (40,20))
    paired = [summarize(observe(*d,20)) for d in [(100,140),(140,100)]]
    eq([e.mean for e in paired], [120,120])
    eq((min(e.forward for e in paired) + min(e.reverse for e in paired))/2, 100)

    evidence = ("path-alpha","phase-group-1",60,100)
    bound = phase_bound(unequal,evidence)
    eq(bound, (10,30))
    eq(phase_bound(unequal, ("other","phase-group-1",60,100)), None)
    eq(phase_bound(unequal, ("path-alpha","phase-group-2",60,100)), None)
    eq(phase_bound(unequal), None)
    invalid(lambda: phase_bound(unequal,("path-alpha","phase-group-1",201,300)),
            "direction bound contradicts path sum")
    eq(assess(bound,30), "WITHIN")
    eq(assess(bound,20), "STRADDLES")
    eq(assess(bound,9), "OUTSIDE")
    eq(assess(None,0), "UNKNOWN")

    grid = 0
    for df, dr, theta, shared in product(range(9),range(9),(-10,-2,0,2,10),(0,1,10)):
        a = summarize(observe(df,dr,theta))
        b = summarize(observe(dr,df,theta), "path-beta")
        assert a.symmetric - theta == F(df-dr,2)
        assert a.mean == F(df+dr,2)
        assert mirrored(a,b,True,True) == (theta,F(df-dr,2))
        c = summarize(observe(df+shared,dr+shared,theta))
        assert (c.mean,a.symmetric) == (a.mean+shared,c.symmetric)
        assert phase_bound(a,("path-alpha","phase-group-1",df-dr,df-dr)) == (theta,theta)
        grid += 1
    print("SYNTHETIC ONLY; no clock or network actions")
    print("baseline / equal-sum directional / common change:", [(e.mean,e.symmetric)
                                                                 for e in (base,unequal,common)])
    print(f"PASS: {fixed} fixed checks and {grid} directional contrasts")


if __name__ == "__main__":
    main()
