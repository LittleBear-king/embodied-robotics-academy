"""Synthetic rank and compatibility audit, no hardware, clock or I/O."""
from fractions import Fraction as F
from itertools import combinations, product

def solve(rows):
    if not rows or any(None in row for row in rows):
        return 'UNKNOWN',None
    x2=sum(x*x for x,_,_ in rows)
    u2=sum(u*u for _,u,_ in rows)
    xu=sum(x*u for x,u,_ in rows)
    xy=sum(x*y for x,_,y in rows)
    uy=sum(u*y for _,u,y in rows)
    det=x2*u2-xu*xu
    if det:
        a,b=F(xy*u2-uy*xu,det),F(uy*x2-xy*xu,det)
        if any(a*x+b*u!=y for x,u,y in rows):
            return 'INCONSISTENT',None
        return 'UNIQUE',(a,b)
    if any((x1*y2!=x2*y1 or u1*y2!=u2*y1)
           for (x1,u1,y1),(x2,u2,y2) in combinations(rows,2)):
        return 'INCONSISTENT',None
    if any(x==u==0 and y for x,u,y in rows):
        return 'INCONSISTENT',None
    return 'UNIDENTIFIABLE',None

def eq(a,b):
    if a!=b:
        raise RuntimeError((a,b))

eq(solve([(1,1,5),(5,5,25),(25,25,125)]),('UNIDENTIFIABLE',None))
eq(solve([(1,1,5),(5,0,10),(10,1,23)]),('UNIQUE',(2,3)))
eq(solve([(1,1,5),(5,0,10),(10,1,24)]),('INCONSISTENT',None))
eq(solve([(1,1,5),(5,5,24)]),('INCONSISTENT',None))
eq(solve([(0,0,1)]),('INCONSISTENT',None))
eq(solve([(0,0,0)]),('UNIDENTIFIABLE',None))
eq(solve([(1,None,5)]),('UNKNOWN',None))
eq(solve([]),('UNKNOWN',None))

# Oracle from a row pair, checked by direct substitution; no Gram matrix.
def oracle(rows):
    for (x,u,y),(z,v,w) in combinations(rows,2):
        d=x*v-z*u
        if d:
            a,b=F(y*v-w*u,d),F(x*w-z*y,d)
            return ('UNIQUE',(a,b)) if all(a*p+b*q==r for p,q,r in rows) else ('INCONSISTENT',None)
    pivot=next(((x,u,y) for x,u,y in rows if x or u),None)
    if pivot is None:
        return ('INCONSISTENT' if any(y for _,_,y in rows) else 'UNIDENTIFIABLE',None)
    x,u,y=pivot
    a,b=(F(y,x),0) if x else (0,F(y,u))
    return ('UNIDENTIFIABLE' if all(a*p+b*q==r for p,q,r in rows) else 'INCONSISTENT',None)

tiny=list(product((-1,0,1),repeat=3))
n=0
for trace in product(tiny,repeat=3):
    eq(solve(trace),oracle(trace)); n+=1
print(f'MC085: {n} independent exact rank/compatibility contrasts; collinear not unique, full rank (2,3)')
