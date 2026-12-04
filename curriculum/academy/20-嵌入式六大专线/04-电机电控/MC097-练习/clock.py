"""Closed integer intervals on fictitious clocks; no real I/O."""
from itertools import product

def align(a, b, da, db, shared):
    if da is None or db is None:
        return None, "UNKNOWN"
    if shared and da != db:
        return None, "CONFLICT"
    lo, hi = ((b-a, b-a) if shared else
              (b+db[0]-a-da[1], b+db[1]-a-da[0]))
    label = ("BEFORE" if lo > 0 else "AFTER" if hi < 0 else
             "SAME" if lo == hi == 0 else "UNRESOLVED")
    return (lo, hi), label

def check(actual, wanted):
    if actual != wanted:
        raise AssertionError((actual,wanted))

fixed = [
    ((10,13,(-2,2),(-2,2),False), ((-1,7),"UNRESOLVED")),
    ((10,13,(-2,2),(-2,2),True), ((3,3),"BEFORE")),
    ((10,14,(-2,2),(-2,2),False), ((0,8),"UNRESOLVED")),
    ((10,15,(-2,2),(-2,2),False), ((1,9),"BEFORE")),
    ((10,5,(-2,2),(-2,2),False), ((-9,-1),"AFTER")),
    ((10,10,(-2,2),(-2,2),True), ((0,0),"SAME")),
    ((10,13,None,(-2,2),False), (None,"UNKNOWN")),
    ((10,13,(-2,2),(-2,1),True), (None,"CONFLICT")),
]
for inputs, expected in fixed:
    actual=align(*inputs)
    check(actual,expected)
    print(inputs, actual)

intervals=[(a,b) for a,b in product(range(-2,3),repeat=2) if a<=b]
count=0
for a,b,da,db,shared in product(range(5),range(5),intervals,intervals,(False,True)):
    if shared and da!=db:
        continue
    deltas={y-x for x,i in ((a+i,i) for i in range(da[0],da[1]+1))
            for y,j in ((b+j,j) for j in range(db[0],db[1]+1))
            if not shared or i==j}
    signs={-1 if d<0 else 1 if d>0 else 0 for d in deltas}
    mapping={frozenset({-1}):"AFTER",frozenset({0}):"SAME",frozenset({1}):"BEFORE"}
    check(align(a,b,da,db,shared),
          ((min(deltas),max(deltas)),mapping.get(frozenset(signs),"UNRESOLVED")))
    count+=1
print(f"PASS {len(fixed)} fixed, {count} independent")
