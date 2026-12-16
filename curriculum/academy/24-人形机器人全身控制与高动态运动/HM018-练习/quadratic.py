from fractions import Fraction as F
from itertools import product


def check(ok, name):
    if not ok:
        raise ValueError(name)


def classify(a, b, c, lo, hi):
    check(all(type(t) is F for t in (a,b,c,lo,hi)), "explicit exact fractions")
    check(lo <= hi, "ordered closed interval")
    candidates = [lo,hi]
    if a > 0:
        turning = -b/(2*a)
        if lo < turning < hi:
            candidates.append(turning)
    return min((a*x*x+b*x+c,x) for x in candidates)


def certificate(a,b,c,lo,hi,y,x):
    # Independent: certify the residual globally using convexity or chord.
    check(lo <= x <= hi and a*x*x+b*x+c == y, "attainment")
    if lo == hi:
        return
    if a >= 0:
        d = 2*a*x+b
        check((x == lo and d >= 0) or (x == hi and d <= 0)
              or (lo < x < hi and d == 0), "tangent direction")
    else:
        check(a*lo*lo+b*lo+c >= y and a*hi*hi+b*hi+c >= y, "chord endpoints")


def main():
    lo, hi = F(-1),F(1)
    a,b,c = F(1),F(-2,3),F(1,12)
    coarse = min(a*x*x+b*x+c for x in (lo,F(0),hi))
    result = classify(a,b,c,lo,hi)
    check(coarse == F(1,12) and result == (F(-1,36),F(1,3)), "counterexample oracle")
    count = 0
    points = list(map(F,(-1,0,1)))
    for a,b,c,lo,hi in product(points,repeat=5):
        if lo > hi:
            continue
        certificate(a,b,c,lo,hi,*classify(a,b,c,lo,hi))
        count += 1
    check(classify(F(1),F(0),F(0),F(-1),F(1)) == (F(0), F(0)), "touching zero")
    check(classify(F(0),F(0),F(2),F(1),F(1)) == (F(2), F(1)), "singleton")
    for data in [(F(1),F(0),F(0),F(1),F(0)), (1,F(0),F(0),F(0),F(1))]:
        try:
            classify(*data)
        except ValueError:
            continue
        raise RuntimeError("malformed contract accepted")
    print("sample minimum:",coarse)
    print("closed interval minimum and witness:",*result)
    print("independent certificates:",count)
    print("zero, singleton, malformed scope: OK")


if __name__ == "__main__":
    main()
