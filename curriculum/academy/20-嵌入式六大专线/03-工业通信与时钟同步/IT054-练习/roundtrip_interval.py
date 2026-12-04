from fractions import Fraction as F
from itertools import product


def bounds(f, g, p, q, s):
    if any(lo > hi for lo, hi in (f, g, p, q, s)):
        raise ValueError("reversed interval")
    if min(p[0], q[0], s[0]) < 0:
        raise ValueError("negative physical duration")
    fl, fh = f
    gl, gh = g
    pl, ph = p
    ql, qh = q
    sl, sh = s
    if max(pl+ql, fl+gl) > sh or min(ph+qh, fh+gh) < sl:
        return None
    lo = max(fl-ph, ql-gh, fl+ql-sh, sl-ph-gh)
    hi = min(fh-pl, qh-gl, sh-pl-gl, fh+qh-sl)
    return (lo, hi) if lo <= hi else None


def witness(z, f, g, p, q, s):
    xlo, xhi = max(p[0],f[0]-z), min(p[1],f[1]-z)
    ylo, yhi = max(q[0],g[0]+z), min(q[1],g[1]+z)
    total = max(s[0], xlo+ylo)
    if xlo > xhi or ylo > yhi or total > min(s[1], xhi+yhi):
        return None
    x = max(xlo, total-yhi)
    return x, total-x


def nonnegative_pair(f, g):
    return (-g, f) if f+g >= 0 else None


def summary(interval, limit):
    if limit < 0:
        raise ValueError("negative tolerance")
    if interval is None:
        return "INCONSISTENT", None, None, None
    lo, hi = map(F, interval)
    if lo > hi:
        raise ValueError("reversed interval")
    best = 0 if lo <= 0 <= hi else min(abs(lo),abs(hi))
    worst = max(abs(lo),abs(hi))
    label = "GUARANTEED" if worst <= limit else "IMPOSSIBLE" if best > limit else "POSSIBLE_ONLY"
    return label, best, worst, (lo+hi)/2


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

    case = ((112,116),(76,80),(85,110),(70,96),(194,194))
    eq(nonnegative_pair(114,78), (-78,114))
    eq(nonnegative_pair(3,-3), (3,3))
    eq(nonnegative_pair(3,-4), None)
    eq(bounds(*case[:-1],(0,1000)), (2,20))
    eq(bounds(*case), (4,18))
    eq(witness(4,*case), (110,84))
    eq(witness(18,*case), (98,96))
    eq(witness(11,*case), (103,91))
    eq(witness(2,*case), None)
    eq(witness(20,*case), None)
    eq(witness(F(17,4),*case), (F(439,4),F(337,4)))
    eq(bounds(*case[:-1],(197,198)), None)
    eq(bounds((112,116),(76,80),(0,200),(0,200),(194,194)), (-80,116))
    eq(bounds((112,116),(76,80),(0,200),(0,200),(188,188)), (-76,112))
    eq(bounds((F(1,2),1),(0,F(1,2)),(0,1),(0,1),(1,1)), (F(-1,2),1))
    eq(summary((4,18),18), ("GUARANTEED",4,18,11))
    eq(summary((4,18),10), ("POSSIBLE_ONLY",4,18,11))
    eq(summary((4,18),4), ("POSSIBLE_ONLY",4,18,11))
    eq(summary((4,18),3), ("IMPOSSIBLE",4,18,11))
    eq(summary((-6,9),0), ("POSSIBLE_ONLY",0,9,F(3,2)))
    eq(summary((-12,-7),12), ("GUARANTEED",7,12,F(-19,2)))
    eq(summary(None,10), ("INCONSISTENT",None,None,None))
    invalid(lambda: bounds(*case[:-1],(194,193)), "reversed interval")
    invalid(lambda: bounds(*case[:-1],(-1,194)), "negative physical duration")
    invalid(lambda: summary((4,18),-1), "negative tolerance")

    obs = [(-1,0), (0,0), (0,1), (1,2), (0,3)]
    durations = [(0,0), (0,1), (1,2), (0,2)]
    totals = [(0,0),(0,1),(1,2),(2,2),(3,4),(0,4)]
    grid = 0
    pts = tuple(F(i,2) for i in range(5))
    for f,g,p,q,s in product(obs,obs,durations,durations,totals):
        candidates = []
        for x,y in product(pts, repeat=2):
            if not (p[0] <= x <= p[1] and q[0] <= y <= q[1] and s[0] <= x+y <= s[1]):
                continue
            for z in (F(i,2) for i in range(-6,7)):
                if f[0] <= x+z <= f[1] and g[0] <= y-z <= g[1]:
                    candidates.append(z)
        projected = bounds(f,g,p,q,s)
        expected = (min(candidates),max(candidates)) if candidates else None
        assert projected == expected, ((f,g,p,q,s), projected, expected)
        if projected is not None:
            for z in projected:
                x,y = witness(z,f,g,p,q,s)
                assert p[0] <= x <= p[1] and q[0] <= y <= q[1]
                assert s[0] <= x+y <= s[1] and f[0] <= x+z <= f[1] and g[0] <= y-z <= g[1]
        grid += 1
    print("SYNTHETIC ONLY; no clock or network access")
    print("direction-only:", bounds(*case[:-1],(0,1000)), "coupled:", bounds(*case))
    print(f"PASS: {fixed} fixed checks and {grid} interval-grid projections")


if __name__ == "__main__":
    main()
