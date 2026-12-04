"""Exact dimensionless two-node cooling landmarks; no I/O besides summary."""
from fractions import Fraction as F
from itertools import product
from math import log

def model(w,s,q):
    # q = exp(-t), model modes have rates 1 and 4.
    a,b=F(w+s,3),F(w-2*s,3)
    return 2*a*q+b*q**4,a*q-b*q**4

def audit(values, limit):
    return tuple('WITHIN' if w<=limit else 'ABOVE' for w,_ in values)

def eq(a,b):
    if a!=b:
        raise RuntimeError((a,b))

half=F(1,2)
eq(model(9,0,half),(F(51,16),F(21,16)))
eq(model(9,0,half**2),(F(387,256),F(189,256)))
eq(model(6,3,half),(3,F(3,2)))
eq(model(12,0,half),(F(17,4),F(7,4)))
eq(model(0,0,half),(0,0))
eq(model(0,9,half),(F(21,8),F(15,8)))
eq(audit([model(9,0,half**k) for k in range(3)],3),('ABOVE','ABOVE','WITHIN'))
eq(audit([model(6,3,half)],3),('WITHIN',))
eq(audit([model(9,0,F(31,64)),model(9,0,F(15,32))],3),('ABOVE','WITHIN'))
# Matrix for one half-landmark; computed once by matching initial value
# and the characteristic polynomial of the physical balance matrix.
# exp(A ln 2) = (31 I + 7 A)/48, A = ((-2,2),(1,-3)).
count=0
for w,s in product(range(16),repeat=2):
    x,y=F(w),F(s)
    for k in range(13):
        eq(model(w,s,half**k),(x,y))
        xx,yy=(17*x+14*y)/48,(7*x+10*y)/48
        if not (min(xx,yy)>=0 and xx/2+yy<=x/2+y):
            raise RuntimeError((x,y,xx,yy))
        x,y=xx,yy
        count+=1
print(f'MC074: {count} exact state comparisons; threshold 3 bracket ({log(2):.6f}, {2*log(2):.6f}]')
