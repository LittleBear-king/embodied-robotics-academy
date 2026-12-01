"""Manufactured power curves; no real speed, coastdown or equipment."""
from fractions import Fraction as F
from itertools import product

BASE=(F(2),F(3),F(1,2))
DELTAS=(F(1),F(-2),F(1))
NARROW=(F(99,100),F(1),F(101,100))
WIDE=(F(1,2),F(1),F(3))

def p(coef,x):
    return sum(c*x**k for k,c in enumerate(coef,1))

def split(x, drag_quad, field_quad):
    return 2*x+drag_quad*x*x+field_quad*x*x+F(1,2)*x**3

def interpolate(xs,ys,x):
    # Lagrange on p(x)/x, independent of coefficient representation.
    assert all(t>0 for t in xs) and len(set(xs))==len(xs)
    result=0
    for j,(t,y) in enumerate(zip(xs,ys)):
        f=F(1)
        for k,s in enumerate(xs):
            if j!=k:
                f*=(x-s)/(t-s)
        result+=f*y/t
    return x*result

def main():
    shifted=tuple(a+d for a,d in zip(BASE,DELTAS))
    assert min(shifted)>0
    for x in NARROW+WIDE:
        assert p(shifted,x)-p(BASE,x)==x*(x-1)**2
        assert split(x,F(1),F(2))==split(x,F(2),F(1))==p(BASE,x)
    close=max(abs(p(shifted,x)-p(BASE,x)) for x in NARROW)
    far=abs(p(shifted,F(3))-p(BASE,F(3)))
    assert close==F(101,10**6) and far==12
    perturbed=F(1,10000)
    spans=[]
    for grid in [NARROW,WIDE]:
        max_error=max(abs(interpolate(grid,[p(BASE,x)+d*perturbed for x,d in zip(grid,sign)],
                                      F(2))-p(BASE,F(2)))
                      for sign in product((-1,1), repeat=3))
        spans.append(max_error)
    assert spans[0]>1 and spans[1]<F(1,100)
    assert p(BASE,F(0))==0 and p(shifted,F(0))==0
    print('PASS: duplicate-quadratic structural ambiguity, near-band perturbation and wide validation')
    print('synthetic narrow maximum difference',close,'held-out at 3',far)
    print('in-band-to-query perturbation bounds narrow vs wide',*spans)
    print('No real equipment or component loss identification.')

if __name__=='__main__':
    main()
