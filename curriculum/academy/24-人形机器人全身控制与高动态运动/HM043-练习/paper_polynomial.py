from fractions import Fraction as F
from itertools import product
from math import comb


def same(label, got, expected):
    if got != expected:
        raise ValueError(f"{label}: {got!r} != {expected!r}")


def b_eval(b, t):
    return sum(b[i]*comb(3,i)*t**i*(1-t)**(3-i) for i in range(4))


def powers(b):
    a,b,c,d = b
    return a, 3*(b-a), 3*(a-2*b+c), -a+3*b-3*c+d


def p_eval(a, t):
    x = F(0)
    for c in reversed(a):
        x = x*t+c
    return x


def bern(a):
    a,b,c,d = a
    return a, a+b/3, a+2*b/3+c/3, a+b+c+d


def reference_substitution(b, shift, scale):
    a = powers(b)
    coeff = tuple(sum(a[i]*comb(i,j)*shift**(i-j)*scale**j
                      for i in range(j,4)) for j in range(4))
    return bern(coeff)


def midpoint_split(b):
    a = tuple((x+y)/2 for x,y in zip(b,b[1:]))
    d = tuple((x+y)/2 for x,y in zip(a,a[1:]))
    m = (d[0]+d[1])/2
    return (b[0],a[0],d[0],m),(m,d[1],a[2],b[3])


def main():
    h = (F(0),F(4,3),F(0),F(0))
    fixed = {F(0): F(0), F(1,2): F(1,2), F(1):F(0),
             F(1,3):F(16,27), F(1,4):F(9,16), F(3,4):F(3,16)}
    for t, value in fixed.items():
        same("fixed paper polynomial witness", b_eval(h,t), value)
    same("coarse sampling misses a violation",
         max(b_eval(h,t) for t in (F(0),F(1,2),F(1))) <= F(1,2), True)
    same("precise violating point", b_eval(h,F(1,3)) > F(1,2), True)
    left,right = midpoint_split(h)
    same("literal left coefficients", left, (0,F(2,3),F(2,3),F(1,2)))
    same("literal right coefficients", right, (F(1,2),F(1,3),0,0))
    same("narrow certificate", max(left+right), F(2,3))
    same("right half exposes wrong shift mutation",
         (b_eval(left,F(0)),b_eval(right,F(0))), (0,F(1,2)))
    same("raw coefficient bound only", max(h), F(4,3))
    same("factorization at exact extremum", b_eval(h,F(1,3)), F(16,27))
    points = tuple(F(j,8) for j in range(9))
    tested = 0
    for b in product((F(-1),F(0),F(1)), repeat=4):
        a = powers(b)
        same("round trip basis", bern(a), b)
        left,right = midpoint_split(b)
        same("independent left substitute", left, reference_substitution(b,F(0),F(1,2)))
        same("independent right substitute", right, reference_substitution(b,F(1,2),F(1,2)))
        same("child bounds are nested", min(b) <= min(left+right) <= max(left+right) <= max(b), True)
        for t in points:
            actual = b_eval(b,t)
            same("ordinary power evaluation", actual, p_eval(a,t))
            same("convex coefficient bound", min(b) <= actual <= max(b), True)
            same("left local parameter", b_eval(left,t), p_eval(a,t/2))
            same("right local parameter", b_eval(right,t), p_eval(a,(1+t)/2))
        tested += 1
    same("grid size", tested, 81)
    print("HM043 offline paper polynomial proposition PASS")
    print(f"coefficient_cases={tested}; global_node_pairs={tested*len(points)}; local_node_pairs={2*tested*len(points)}")
    print("fixed rational maximum, wrong-shift mutation and finite-sample counterexample PASS")


if __name__ == "__main__":
    main()
