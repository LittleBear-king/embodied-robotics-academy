from fractions import Fraction as F
from itertools import product

GRID = tuple(F(i,4) for i in range(-4,9))


def need(ok,label):
    if not ok:
        raise ValueError(label)


def solve(lo,hi,g,b):
    need(lo<=hi,"nonempty primary domain")
    s = max(F(0),g-hi)
    left = max(lo,g-s)
    x = min(hi,max(left,b))
    return s, x


def explicit(lo,hi,g,b):
    # Exhaustive exact audit only for this deliberately grid-aligned fixture.
    rows = []
    for x in GRID:
        if lo<=x<=hi:
            s=min(t for t in range(17) if F(t,4)>=g-x)
            rows.append((F(s,4)**2,(x-b)**2,F(s,4),x))
    return min(rows)[2:]


def main():
    lo,hi=F(-1),F(2)
    probes=[F(v,4) for v in range(-4,9)]
    checks=0
    for g,b in product(probes+[F(9,4),F(3)],probes):
        need(solve(lo,hi,g,b)==explicit(lo,hi,g,b),"nested sets versus catalogue")
        checks+=1
    need(solve(lo,hi,F(1),F(-1))==(0,1),"feasible threshold")
    need(solve(lo,hi,F(3),F(-1))==(1,2),"unattainable threshold, positive slack")
    for weight in (F(0),F(1),F(5),F(10),F(100)):
        eps=1/(1+weight)
        need((1-eps)**2+weight*eps**2<1,"finite weighted blend not lexicographic")
    try:
        solve(F(2),F(1),F(0),F(0))
    except ValueError:
        pass
    else:
        raise RuntimeError("reversed interval accepted")
    print("independent nested feasibility comparisons:",checks)
    print("zero slack, positive slack, and finite-weight counterexample: OK")


if __name__=="__main__":
    main()
