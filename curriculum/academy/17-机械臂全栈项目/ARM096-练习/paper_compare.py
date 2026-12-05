"""Closed paper records and two-state toy; no real systems or data."""
from collections import Counter
from fractions import Fraction
LABELS = ("S","F-align","F-place","A","U")
GROUPS = ("clean","shift","ambig")
DESIGN = tuple(f"{g}-{n}" for g in GROUPS for n in range(1,5))
DATA = tuple(zip(DESIGN,
    ("S","S","S","S", "F-align","F-align","S","U", "A","U","S","F-align"),
    ("S","S","S","F-place", "S","S","S","U", "F-place","S","U","F-align")))
def interval(label):
    if label not in LABELS: raise ValueError("bad label")
    return int(label=="S"), int(label in ("S","U"))
def contrast(pairs):
    lo=hi=0
    for a,b in pairs:
        amin,amax=interval(a)
        bmin,bmax=interval(b)
        lo+=bmin-amax
        hi+=bmax-amin
    return lo,hi
def summarize(records):
    table={}
    for key,a,b in records:
        if key not in DESIGN or key in table: raise ValueError("bad or duplicate key")
        interval(a)
        interval(b)
        table[key]=(a,b)
    pairs=[table.get(k,("U","U")) for k in DESIGN]
    both=Counter((a=="S",b=="S") for a,b in pairs if a!="U" and b!="U")
    def counts(records):
        return tuple(tuple(c[label] for label in LABELS) for c in map(Counter,zip(*records)))
    return dict(n=len(pairs), totals=counts(pairs), gap_count=contrast(pairs),
                complete=tuple(both[x] for x in ((True,True),(True,False),(False,True),(False,False))),
                groups={g:counts(pairs[i*4:i*4+4]) for i,g in enumerate(GROUPS)})
def toy_walk(policy, forced_bad):
    if policy not in ("rules","demo-only") or type(forced_bad) is not bool: raise ValueError("bad toy")
    state="good"
    path=[state]
    for step in (0,1):
        choice="repair" if policy=="rules" and state=="bad" else "keep"
        if step==0 and forced_bad: state="bad"
        elif choice=="repair": state="good"
        path.append(state)
    return tuple(path)
if __name__=="__main__":
    r=summarize(DATA)
    print(LABELS)
    print(r)
    print(tuple(Fraction(v,r["n"]) for v in r["gap_count"]))
    for p in ("rules","demo-only"):
        for b in (False,True): print(p,b,toy_walk(p,b))
