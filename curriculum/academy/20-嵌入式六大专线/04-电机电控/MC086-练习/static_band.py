"""Synthetic bilateral static-friction interval audit; no I/O or actions."""
from fractions import Fraction as F
from itertools import product

def bound(samples, epoch='A'):
    if epoch!='A':
        return 'UNKNOWN'
    lo,hi=0,None
    for x,meaning in samples:
        if meaning=='UNKNOWN':
            continue
        if x<0 or meaning not in ('STUCK','MOVE'):
            return 'INVALID'
        if meaning=='STUCK':
            lo=max(lo,x)
        else:
            hi=x if hi is None else min(x,hi)
    if hi is not None and lo>=hi:
        return 'CONFLICT'
    return lo,hi

def verdict(interval, x):
    if isinstance(interval,str):
        return interval
    lo,hi=interval
    return 'STUCK' if x<=lo else 'MOVE' if hi is not None and x>=hi else 'UNKNOWN'

def eq(actual,want):
    if actual!=want:
        raise RuntimeError((actual,want))

pos=bound([(2,'STUCK'),(3,'UNKNOWN'),(4,'MOVE')])
neg=bound([(3,'STUCK'),(4,'STUCK'),(5,'MOVE'),(7,'MOVE')])
eq((pos,neg),((2,4),(4,5)))
eq((verdict(pos,4),verdict(neg,4)),('MOVE','STUCK'))
eq(verdict(pos,3),'UNKNOWN')
eq(bound([(6,'STUCK'),(5,'MOVE')]),'CONFLICT')
eq(bound([(2,'STUCK'),(2,'MOVE')]),'CONFLICT')
eq(bound([(5,'MOVE')],epoch='B'),'UNKNOWN')
eq(bound([(1,'STUCK'),(10,'UNKNOWN')]),(1,None))
eq(bound([]),(0,None))

# Independent forward test over exact thresholds on a half-integer mesh.
# Candidate grid spans 0 to 5, whereas constraints/query inputs are in [0,4].
count=0
alphabet=('STUCK','MOVE','UNKNOWN')
for states in product(alphabet,repeat=5):
    samples=list(enumerate(states))
    b=bound(samples)
    compatible=[F(i,2) for i in range(11) if all(
       meaning=='UNKNOWN' or (x<=F(i,2))==(meaning=='STUCK')
       for x,meaning in samples)]
    for x in range(5):
        flags={x<=z for z in compatible}
        expected={frozenset():'CONFLICT',frozenset({True}):'STUCK',
                  frozenset({False}):'MOVE',frozenset({False,True}):'UNKNOWN'}
        eq(verdict(b,x),expected[frozenset(flags)])
        count+=1
print(f'MC086: {count} exact directional contrasts; positive [2,4), negative magnitude [4,5)')
