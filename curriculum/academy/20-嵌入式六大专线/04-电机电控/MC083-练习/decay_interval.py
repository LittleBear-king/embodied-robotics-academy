"""Paper-only decay estimate and median confidence interval. No external I/O."""
from fractions import Fraction as F
from itertools import product
from math import comb, log

def ratio(start,end,base):
    if any(v is None for v in (start,end,base)):
        return 'UNKNOWN'
    a,b=F(start)-base,F(end)-base
    if not a:
        return 'UNIDENTIFIABLE'
    q=b/a
    return q if 0<q<1 else 'INVALID'

def median_interval(rows, independent, common_h):
    if not independent or common_h is None:
        return 'UNKNOWN'
    if F(common_h)<=0 or len(rows)!=9:
        return 'INVALID'
    if len({name for name,*_ in rows})!=9:
        return 'UNKNOWN'
    values=[ratio(x,y,b) for _,x,y,b in rows]
    for flag in ('UNKNOWN','UNIDENTIFIABLE','INVALID'):
        if flag in values:
            return flag
    values.sort()
    return values[1],values[4],values[7]

def eq(a,b):
    if a!=b:
        raise RuntimeError((a,b))

q=(F(1,5),F(1,4),F(1,3),F(2,5),F(1,2),F(3,5),F(2,3),F(3,4),F(4,5))
rows=[(str(i),10,2+8*v,2) for i,v in enumerate(q)]
eq(median_interval(rows,True,2),(F(1,4),F(1,2),F(3,4)))
eq(median_interval(rows,False,2),'UNKNOWN')
eq(median_interval(rows,True,None),'UNKNOWN')
eq(median_interval(rows,True,0),'INVALID')
eq(median_interval(rows[:-1]+[rows[-2]],True,2),'UNKNOWN')
eq(ratio(10,-2,2),'INVALID')
eq(ratio(2,2,2),'UNIDENTIFIABLE')
eq(ratio(-6,-2,2),F(1,2))

# Independent sign configurations and actual sorted synthetic observations.
coverage=0
for flags in product((False,True),repeat=9):
    values=[F(1,4) if flag else F(3,4) for flag in flags]
    r=[(str(i),10,2+8*v,2) for i,v in enumerate(values)]
    low,_,high=median_interval(r,True,2)
    coverage+=low<=F(1,2)<=high
exact=F(sum(comb(9,k) for k in range(2,8)),2**9)
eq(F(coverage,2**9),exact)
eq(exact,F(123,128))
print(f'MC083: {coverage}/512 sign configurations; tau bounds {2/log(4):.6f}/{-2/log(.75):.6f}')
