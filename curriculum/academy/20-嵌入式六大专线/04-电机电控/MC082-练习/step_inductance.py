"""Synthetic first-order step review, exact rational samples, no device/input I/O."""
from fractions import Fraction as F
from itertools import product
from math import log

def estimate(rows, terminal, resistance, step=1):
    if terminal is None or resistance is None or any(x is None for x in rows):
        return 'UNKNOWN'
    if len(rows)<3 or resistance<=0 or step<=0:
        return 'INVALID'
    terminal=F(terminal)
    values=list(map(F,rows))
    gaps=[terminal-v for v in values]
    if gaps[0]==0:
        return 'UNIDENTIFIABLE'
    q=gaps[1]/gaps[0]
    if not 0<q<1:
        return 'INVALID'
    r=tuple(x-(terminal-gaps[0]*q**k) for k,x in enumerate(values))
    return q,r,'EXACT' if not any(r) else 'MISMATCH'

def eq(a,b):
    if a!=b:
        raise RuntimeError((a,b))

gold=(0,4,6,7)
eq(estimate(gold,8,2),(F(1,2),(0,0,0,0),'EXACT'))
eq(estimate((0,4,5,7),8,2),(F(1,2),(0,0,-1,0),'MISMATCH'))
eq(estimate((8,8,8),8,2),'UNIDENTIFIABLE')
eq(estimate((0,4,6),None,2),'UNKNOWN')
eq(estimate((0,4,None),8,2),'UNKNOWN')
eq(estimate((0,8,8),8,2),'INVALID')
eq(estimate((0,-1,2),8,2),'INVALID')
eq(estimate((8,4,2,1),0,2),(F(1,2),(0,0,0,0),'EXACT'))

# Independent convex recurrence, not an exponential powers construction.
count=0
for target,initial,q,n,defect in product(range(-3,4),range(-4,5),
        (F(1,4),F(1,2),F(3,4)),range(3,9),(-1,0,1)):
    if initial==target:
        continue
    clean=[F(initial)]
    for _ in range(n-1):
        clean.append(q*clean[-1]+(1-q)*target)
    shown=clean[:]
    shown[-1]+=defect
    expected=(q,(0,)*(n-1)+(defect,),'MISMATCH' if defect else 'EXACT')
    eq(estimate(shown,target,2),expected)
    count+=1
print(f'MC082: {count} exact recurrence contrasts; L={2/log(2):.6f} in the synthetic unit example')
