"""Paper-only event delay and phase. No actual events, clocks, devices, or inputs."""
from fractions import Fraction as F
from itertools import product

def audit(rows, offset, epoch='A'):
    if not rows or offset is None or epoch!='A' or any(a is None or b is None for a,b in rows):
        return 'UNKNOWN'
    low,high=offset
    if low>high:
        return 'INVALID'
    shifts={b-a for a,b in rows}
    if len(shifts)!=1:
        return 'CONFLICT'
    shift=next(iter(shifts))
    lo,hi=max(0,shift-high),shift-low
    return (lo,hi) if hi>=lo else 'CONFLICT'

def phase(delay,period):
    return -F(delay,period)

def eq(a,b):
    if a!=b:
        raise RuntimeError((a,b))

rows=((0,3),(8,11),(16,19))
eq(audit(rows,(0,3)),(0,3))
eq(audit(rows,(3,3)),(0,0))
eq(audit(rows,(0,0)),(3,3))
eq(audit(rows,(1,2)),(1,2))
eq(audit(rows,None),'UNKNOWN')
eq(audit(rows,(3,3),epoch='B'),'UNKNOWN')
eq(audit(((0,3),(8,12)),(0,3)),'CONFLICT')
eq(audit(rows,(4,5)),'CONFLICT')
eq(audit(rows,(5,4)),'INVALID')
eq(phase(3,12),F(-1,4))
eq(phase(15,12)-phase(3,12),-1)

# Independently enumerate admissible switch-free clock and delay pairs.
count=0
for shift,lo,hi in product(range(-4,9),range(-4,5),range(-4,5)):
    if lo>hi:
        continue
    matches=sorted({d for d,o in product(range(13),range(lo,hi+1))
                    if all(a+d+o==b for a,b in ((0,shift),(2,2+shift)))})
    eq(audit(((0,shift),(2,2+shift)),(lo,hi)),
       (matches[0],matches[-1]) if matches else 'CONFLICT')
    count+=1
print(f'MC087: {count} independent clock/delay enumerations; same observed shift 3, true lag 0 or 3')
