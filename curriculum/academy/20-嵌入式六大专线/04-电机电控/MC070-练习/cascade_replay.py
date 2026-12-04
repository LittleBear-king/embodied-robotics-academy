"""Synthetic acceptance contract; no devices, clocks, files or controller."""
from dataclasses import dataclass, replace
from itertools import product

@dataclass(frozen=True)
class Row:
    tick: int
    generation: str
    raw: int
    limited: int
    adopted: int
    integral: int

# Frozen hand gold: coasting stage and first opposite sign are distinct.
GOLD = (
    Row(0,'A',7,3,3,0), Row(1,'A',7,3,3,0),
    Row(2,'A',7,3,3,0), Row(3,'B',0,0,0,0),
    Row(4,'B',0,0,0,0), Row(5,'B',-8,-3,-3,0),
    Row(6,'B',-8,-3,-3,0), Row(7,'B',-2,-2,-2,-1),
)

def review(rows, version):
    if version != 'paper-v1' or len(rows) != 8:
        return 'UNKNOWN'
    expected_ticks = tuple(range(8))
    if tuple(r.tick for r in rows) != expected_ticks:
        return 'UNKNOWN'
    if any(any(type(x) is not int for x in (r.raw,r.limited,r.adopted,r.integral))
           for r in rows):
        return 'UNKNOWN'
    faults = []
    if any(r.generation != ('A' if r.tick < 3 else 'B') for r in rows):
        faults.append('GEN')
    if any(r.limited != max(-3,min(r.raw,3)) or abs(r.adopted)>3 for r in rows):
        faults.append('LIMIT')
    if any(r.adopted != r.limited for r in rows):
        faults.append('ADOPT')
    if any(r.adopted for r in rows[3:5]) or rows[5].adopted >= 0:
        faults.append('REV')
    old = 0
    for r in rows:
        if abs(r.raw)>3 and (r.integral-old)*r.raw>0:
            faults.append('WINDUP')
            break
        old = r.integral
    return tuple(faults) if faults else 'PASS'

def change(tick, **k):
    return tuple(replace(r, **k) if r.tick==tick else r for r in GOLD)

def equal(actual, expected):
    if actual != expected:
        raise RuntimeError((actual,expected))

for rows, version, want in [
    (GOLD,'paper-v1','PASS'),
    (GOLD,'paper-v2','UNKNOWN'),
    (GOLD[:-1],'paper-v1','UNKNOWN'),
    (GOLD[:4]+GOLD[3:7],'paper-v1','UNKNOWN'),
    (GOLD[:3]+GOLD[3:5][::-1]+GOLD[5:],'paper-v1','UNKNOWN'),
    (change(3,adopted=None),'paper-v1','UNKNOWN'),
    (change(5,generation='A'),'paper-v1',('GEN',)),
    (change(3,adopted=1),'paper-v1',('ADOPT','REV')),
    (change(4,raw=-2,limited=-2,adopted=-2),'paper-v1',('REV',)),
    (change(5,raw=0,limited=0,adopted=0),'paper-v1',('REV',)),
    (change(1,limited=4,adopted=4),'paper-v1',('LIMIT',)),
    (change(1,integral=1),'paper-v1',('WINDUP',)),
    (change(6,adopted=-4),'paper-v1',('LIMIT','ADOPT')),
    (change(6,integral=-1),'paper-v1',('WINDUP',)),
    (change(7,raw=-3,limited=-3,adopted=-3),'paper-v1','PASS'),
]:
    equal(review(rows,version),want)

# Independent table oracle: isolate row-3 settling, row-5 first reverse,
# and row-6 after reverse. Clipping reference uses an explicit finite lookup.
clip = dict(zip(range(-5,6),[-3,-3,-3,-2,-1,0,1,2,3,3,3]))
count = 0
for tick,x,q,u in product([3,5,6],range(-5,6),range(-4,5),range(-4,5)):
    limit_ok = q == clip[x] and u in (-3,-2,-1,0,1,2,3)
    adopt_ok = (q,u) in [(i,i) for i in range(-4,5)]
    rev_ok = {3:u==0,5:u in (-4,-3,-2,-1),6:True}[tick]
    expected = tuple(tag for tag,ok in
                     [('LIMIT',limit_ok),('ADOPT',adopt_ok),('REV',rev_ok)] if not ok)
    equal(review(change(tick,raw=x,limited=q,adopted=u),'paper-v1'),
          expected or 'PASS')
    count += 1
print(f'MC070: 15 frozen cases; {count} finite table contrasts passed')
