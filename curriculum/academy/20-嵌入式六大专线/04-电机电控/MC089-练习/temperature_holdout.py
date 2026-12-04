"""Synthetic grouped temperature holdout; no devices, datasets, clocks or external I/O."""
from dataclasses import dataclass, replace
from itertools import product

@dataclass(frozen=True)
class Row:
    group: str
    case: str
    t: int
    x: int
    y: int

train=(Row('A','a0',20,1,3),Row('A','a1',20,3,7))
# Frozen reference curve, obtained from training only: slope 2, intercept 1.
def score(rows, model='freeze-1'):
    if model!='freeze-1':
        return 'WRONG_VERSION'
    if not rows or any(None in vars(r).values() for r in rows):
        return 'UNKNOWN'
    if {r.group for r in rows} & {r.group for r in train}:
        return 'LEAK'
    if len({r.case for r in rows})!=len(rows):
        return 'DUPLICATE'
    if {r.t for r in rows}!={30,40}:
        return 'COVERAGE'
    if any({r.x for r in rows if r.t==t}!={1,3} for t in (30,40)):
        return 'UNMATCHED'
    result=[]
    for t in (30,40):
        deviations=[r.y-(2*r.x+1) for r in rows if r.t==t]
        worst=max(map(abs,deviations))
        result.append((t,worst,'WITHIN' if worst<=1 else 'OVER'))
    return tuple(result)

def eq(a,b):
    if a!=b:
        raise RuntimeError((a,b))

good=(Row('B','b0',30,1,3),Row('B','b1',30,3,8),
      Row('C','c0',40,1,3),Row('C','c1',40,3,10))
eq(score(good),((30,1,'WITHIN'),(40,3,'OVER')))
eq(score(good,'refit'),'WRONG_VERSION')
eq(score((replace(good[0],group='A'),*good[1:])),'LEAK')
eq(score((replace(good[0],y=None),*good[1:])),'UNKNOWN')
eq(score(good+(good[0],)),'DUPLICATE')
eq(score(good[:2]),'COVERAGE')
eq(score(good[:-1]),'UNMATCHED')
eq(score(good[::-1]),score(good))

# Independent coordinate gold and categorical residual table, no fitted coefficients.
count=0
for errs in product(range(-3,4),repeat=4):
    rows=tuple(replace(r,y=y+e) for r,y,e in zip(good,(3,7,3,7),errs))
    targets=[]
    for t,a,b in ((30,*errs[:2]),(40,*errs[2:])):
        ext=next(k for k in range(4) if a in range(-k,k+1) and b in range(-k,k+1))
        targets.append((t,ext,'WITHIN' if all(e in (-1,0,1) for e in (a,b)) else 'OVER'))
    eq(score(rows),tuple(targets))
    count+=1
print(f'MC089: 8 fixed cases, {count} independent grouped contrasts; 30 within / 40 over')
