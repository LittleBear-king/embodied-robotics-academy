"""Exact regression of synthetic pairs. No device, I/O, or real measurements."""
from fractions import Fraction as F
from itertools import combinations, product

def fit(rows):
    if len(rows)<2 or any(x is None or y is None for x,y in rows):
        return 'UNKNOWN'
    rows=[(F(x),F(y)) for x,y in rows]
    n=len(rows)
    a=sum(x for x,_ in rows)/n
    b=sum(y for _,y in rows)/n
    d=sum((x-a)**2 for x,_ in rows)
    if not d:
        return 'UNIDENTIFIABLE'
    slope=sum((x-a)*(y-b) for x,y in rows)/d
    offset=b-slope*a
    return slope,offset,tuple(y-slope*x-offset for x,y in rows)

def eq(a,b):
    if a!=b:
        raise RuntimeError((a,b))

x=(0,1,2,3,4)
exact=tuple(zip(x,(1,3,5,7,9)))
curved=tuple(zip(x,(3,2,3,6,11)))
a=fit(exact)
b=fit(curved)
eq(a,(2,1,(0,0,0,0,0)))
eq(b,(2,1,(2,-1,-2,-1,2)))
eq(sum(r*r for r in b[2]),14)
eq(fit([(0,1),(0,3)]),'UNIDENTIFIABLE')
eq(fit([(0,1),(1,None)]),'UNKNOWN')
eq(fit([(0,1)]),'UNKNOWN')
eq(fit([(1,3),(2,5)]),(2,1,(0,0)))
# Exact pair-difference oracle and residual orthogonality, not mean-centered covariance.
count=0
for xx,yy in product(product(range(3),repeat=4),product(range(-1,3),repeat=4)):
    rows=tuple(zip(xx,yy))
    pairs=tuple(combinations(rows,2))
    den=sum((x2-x1)**2 for (x1,_),(x2,_) in pairs)
    result=fit(rows)
    if not den:
        eq(result,'UNIDENTIFIABLE')
    else:
        num=sum((x2-x1)*(y2-y1) for (x1,y1),(x2,y2) in pairs)
        s,o,r=result
        eq(s,F(num,den))
        eq(sum(r),0)
        eq(sum(i*z for i,z in zip(xx,r)),0)
        eq(tuple(i*s+o+z for i,z in zip(xx,r)),yy)
    count+=1
print(f'MC081: {count} exact independent comparisons; equal fit, residual squares 0/14')
