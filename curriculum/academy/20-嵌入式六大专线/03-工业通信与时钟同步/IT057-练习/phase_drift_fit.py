from dataclasses import dataclass, replace
from fractions import Fraction as F
from itertools import combinations, product


@dataclass(frozen=True)
class Sample:
    t: int
    phase: int | None
    radius: int = 1
    era: str = "same-basis"


def checked(rows, gap=15):
    if len(rows) < 2:
        raise ValueError("at least two time anchors")
    if len({r.era for r in rows}) != 1:
        raise ValueError("mixed clock eras")
    if any(r.phase is None or r.radius < 0 for r in rows):
        raise ValueError("missing or malformed observation")
    ds = [b.t-a.t for a,b in zip(rows,rows[1:])]
    if min(ds) <= 0:
        raise ValueError("nonincreasing reference anchors")
    if max(ds) > gap:
        raise ValueError("coverage gap")
    return rows


def least_squares(rows):
    rows = checked(rows)
    n = len(rows)
    xbar = F(sum(r.t for r in rows),n)
    ybar = F(sum(r.phase for r in rows),n)
    xx = sum((r.t-xbar)**2 for r in rows)
    xy = sum((r.t-xbar)*(r.phase-ybar) for r in rows)
    slope = xy/xx
    intercept = ybar-slope*xbar
    errors = tuple(r.phase-intercept-slope*r.t for r in rows)
    ss = sum(e**2 for e in errors)
    se_sq = ss/((n-2)*xx) if n > 2 else None
    return slope,intercept,errors,ss,se_sq


def slope_range(rows):
    rules = []
    for a,b in combinations(checked(rows),2):
        diff, rad = b.phase-a.phase,a.radius+b.radius
        rules.append((F(diff-rad,b.t-a.t),F(diff+rad,b.t-a.t)))
    lo,hi = max(pair[0] for pair in rules),min(pair[1] for pair in rules)
    return (lo,hi) if lo <= hi else None


def intercept_range(rows,slope):
    lo = max(r.phase-r.radius-slope*r.t for r in checked(rows))
    hi = min(r.phase+r.radius-slope*r.t for r in rows)
    return (lo,hi) if lo <= hi else None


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
            raise AssertionError("expected invalid evidence")

    base = [Sample(t,y) for t,y in zip((0,10,20,30),(2,4,5,8))]
    slope, intercept, residual, sse, se_sq = least_squares(base)
    eq((slope,intercept),(F(19,100),F(19,10)))
    eq(residual,(F(1,10),F(1,5),F(-7,10),F(2,5)))
    eq(sse,F(7,10))
    eq(se_sq,F(7,10000))
    eq(slope_range(base),(F(2,15),F(1,4)))
    eq(intercept_range(base,F(2,15)),(3,3))
    eq(intercept_range(base,F(1,4)),(1,1))
    eq(intercept_range(base,F(13,50)),None)
    eq(least_squares([replace(r,phase=r.phase+5) for r in base])[:2],
       (slope,intercept+5))
    eq(slope_range([replace(r,phase=r.phase+5) for r in base]),slope_range(base))
    eq(least_squares([replace(r,t=r.t-15) for r in base])[:2],(slope,F(19,4)))
    eq(slope_range([replace(r,t=r.t-15) for r in base]),slope_range(base))

    step = [replace(r,phase=y) for r,y in zip(base,(0,0,10,10))]
    eq(least_squares(step)[0],F(2,5))
    eq(slope_range(step),None)
    eq(least_squares(step[:2])[0],0)
    eq(least_squares(step[2:])[0],0)
    eq(least_squares(step[:2])[-1],None)
    eq(slope_range(step[:2]),(F(-1,5),F(1,5)))
    flat_clock = [Sample(t,2) for t in (0,10,20,30)]
    changing_bias = [replace(r,phase=r.phase+t) for r,t in zip(flat_clock,(0,2,4,6))]
    freq_only = [Sample(t,y) for t,y in zip((0,10,20,30),(2,4,6,8))]
    eq(changing_bias,freq_only)
    eq(least_squares(changing_bias)[0],F(1,5))
    eq(least_squares(changing_bias)[-1],0)
    eq(slope_range(changing_bias),(F(2,15),F(4,15)))
    invalid(lambda: least_squares(base[:1]),"at least two time anchors")
    invalid(lambda: slope_range(base[:3]+[replace(base[3],era="other")]),"mixed clock eras")
    invalid(lambda: slope_range([base[0],base[0]]),"nonincreasing reference anchors")
    invalid(lambda: slope_range([base[0],base[2]]),"coverage gap")
    invalid(lambda: slope_range(base[:3]+[replace(base[3],phase=None)]),
            "missing or malformed observation")

    choices = ((-1,0),(0,0),(1,0),(-1,1),(0,1),(1,1))
    checked_count = 0
    for terms in product(choices,repeat=3):
        seq = [Sample(t,phase,radius) for t,(phase,radius) in enumerate(terms)]
        candidates = []
        for half_b,half_a in product(range(-8,9),range(-4,5)):
            b,a = F(half_b,2),F(half_a,2)
            if all(abs(a+b*r.t-r.phase) <= r.radius for r in seq):
                candidates.append(b)
        expected = (min(candidates),max(candidates)) if candidates else None
        assert slope_range(seq) == expected, (seq,expected)
        if expected is not None:
            for b in expected:
                a = intercept_range(seq,b)[0]
                assert all(abs(a+b*r.t-r.phase) <= r.radius for r in seq)
        checked_count += 1
    print("SYNTHETIC ONLY; no real clock, network, or device access")
    print("fit / admissible / standard-error squared:", slope,slope_range(base),se_sq)
    print(f"PASS: {fixed} fixed checks and {checked_count} bounded-line comparisons")


if __name__ == "__main__":
    main()
