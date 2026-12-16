from fractions import Fraction as F
from itertools import product
from math import ceil, floor


def check(label, actual, expected):
    if actual != expected:
        raise ValueError(f"{label}: {actual!r} != {expected!r}")


def edges(case, x):
    l, r, a, b = case
    return x+a-l, r-(x+b)


def allowance(cases):
    left = max(l-a for l, _, a, _ in cases)
    right = min(r-b for _, r, _, b in cases)
    return left, right


def direct(cases, x):
    # Test physical-free paper endpoints on each original card.
    return all(l <= x+a and x+b <= r for l,r,a,b in cases)


def reversed_axis(case):
    l,r,a,b = case
    return -r,-l,-b,-a


def project(box, axis):
    a,b,c,d = box
    u,v = axis
    return min(u*a,u*b)+min(v*c,v*d), max(u*a,u*b)+max(v*c,v*d)


def corners(box, axis):
    a,b,c,d = box
    u,v = axis
    vals = tuple(u*p+v*q for p,q in product((a,b),(c,d)))
    return min(vals),max(vals)


def main():
    base = (0,12,2,6)
    rows = ((-2,0,8,True),(0,2,6,True),(2,4,4,True),
            (5,7,1,True),(6,8,0,True),(7,9,-1,False))
    for x,l,r,valid in rows:
        check("named paper margins", edges(base,x), (l,r))
        check("named validity", direct((base,),x), valid)
    check("same total hides invalid row", sum(edges(base,7)), 8)
    check("single named window", allowance((base,)), (-2,6))
    check("signed offset is positive-valid", direct((base,),3), True)
    check("signed offset is negative-invalid", direct((base,),-3), False)
    family = ((0,8,1,3),(2,10,3,5))
    check("true paired family", allowance(family), (-1,5))
    outer = (max(c[0] for c in family)-min(c[2] for c in family),
             min(c[1] for c in family)-max(c[3] for c in family))
    check("invented independent outer bound", outer, (1,3))
    check("invented coupling hides legal paper x", (direct(family,0),outer[0] <= 0 <= outer[1]),
          (True,False))
    no_common = ((0,4,0,4),(0,4,2,6))
    check("no fixed witness", allowance(no_common), (0,-2))
    check("each separately possible", (direct(no_common[:1],0),direct(no_common[1:],-2)), (True,True))
    a,b = allowance(((0,10,F(1,3),F(19,3)),))
    check("integer search window", tuple(range(ceil(a),floor(b)+1)), (0,1,2,3))
    check("wrong rounding witness", direct(((0,10,F(1,3),F(19,3)),),4), False)
    check("signed axis projection", project((1,3,2,4),(F(3,5),F(-4,5))), (F(-13,5),F(1,5)))
    projection_cases = 0
    for u,v in product(range(-2,3), repeat=2):
        check("corner scan is independent", project((1,3,2,4),(u,v)),
              corners((1,3,2,4),(u,v)))
        projection_cases += 1

    cases = (base,*family,(0,4,2,6))
    n = 0
    for u,v in product(cases, repeat=2):
        family = (u,v)
        lo,hi = allowance(family)
        for k in range(-10,19):
            x = F(k,2)
            check("intersection versus direct paper edges", lo <= x <= hi,
                  direct(family,x))
            check("left and right minima", tuple(min(edges(t,x)[j] for t in family) for j in (0,1)),
                  (x-lo,hi-x))
            check("reflection exchanges side labels", tuple(reversed(edges(u,x))),
                  edges(reversed_axis(u),-x))
            check("positive scale preserves containment", direct((u,),x),
                  direct((tuple(3*i for i in u),),3*x))
            n += 1
    print("HM044 offline paper margin PASS")
    print(f"paired case probes={n}; independent axis projections={projection_cases}")
    print("fixed signed, discarded-correlation, no-common and integer witnesses PASS")


if __name__ == "__main__":
    main()
