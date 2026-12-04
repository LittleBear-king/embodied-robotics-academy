"""Synthetic rational interval; no circuits, files, devices or commands."""
from fractions import Fraction as F
from itertools import product

def envelope(th, offset, gain):
    if any(x is None for x in (th,offset,gain)):
        return 'UNKNOWN'
    (tl,th),(ol,oh),(gl,gh) = th,offset,gain
    if tl>th or ol>oh or gl>gh or gl<=0 or tl<oh:
        return 'INVALID'
    return F(tl-oh,gh),F(th-ol,gl)

def band(bounds, quiet, deadline):
    if isinstance(bounds,str):
        return bounds
    low,high = bounds
    return (quiet<low,deadline>=high)

def eq(a,b):
    if a!=b:
        raise RuntimeError((a,b))

gold = ((19,21),(-1,1),(2,3))
eq(envelope(*gold),(F(6),F(11)))
for q,d,expected in [(5,11,(True,True)),(6,11,(False,True)),
                     (5,F(109,10),(True,False)),(6,10,(False,False))]:
    eq(band(envelope(*gold),q,d),expected)
eq(envelope(None,gold[1],gold[2]),'UNKNOWN')
eq(envelope(gold[0],None,gold[2]),'UNKNOWN')
eq(envelope(gold[0],gold[1],None),'UNKNOWN')
for invalid in [((21,19),(-1,1),(2,3)),((19,21),(1,-1),(2,3)),
                ((19,21),(-1,1),(3,2)),((19,21),(-1,1),(0,3)),
                ((0,2),(-1,1),(2,3))]:
    eq(envelope(*invalid),'INVALID')
eq(envelope((1,2),(0,1),(2,3)),(0,1))
eq(band(envelope((1,2),(0,1),(2,3)),0,1),(False,True))

# Independent forward predicate: enumerate combinations and grid values of current.
# No division or formula for the crossing occurs on this side.
offsets=[(a,b) for a in range(-1,2) for b in range(a,2)]
thresholds=[(a,b) for a in range(1,5) for b in range(a,5)]
gains=[(a,b) for a in range(1,4) for b in range(a,4)]
count = 0
for t,o,g in product(thresholds,offsets,gains):
    e=envelope(t,o,g)
    choices=list(product(range(t[0],t[1]+1),range(o[0],o[1]+1),range(g[0],g[1]+1)))
    for tick in range(25):
        i=F(tick,4)
        flags={z*i+b>=v for v,b,z in choices}
        eq(band(e,i,i),(flags=={False},flags=={True}))
        count += 1

# Coupled envelopes must not be claimed attainable if corners are impossible.
pairs=[(19,1,2),(21,-1,3)]
eq(tuple(sorted(F(th-o,g) for th,o,g in pairs)),(F(22,3),F(9)))
print(f'MC072: fixed boundary/unknown cases, {count} independent forward covers passed')
