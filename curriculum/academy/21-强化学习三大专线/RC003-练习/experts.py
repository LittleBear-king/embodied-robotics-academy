"""Variance decomposition for a balanced synthetic demonstration panel."""
from fractions import Fraction as F
from itertools import product
def mean(x): return sum(x,F())/len(x)
def metrics(rows):
    cells={}
    for e,s,r,y in rows:
        if (e,s,r) in cells: raise ValueError('duplicate')
        cells[e,s,r]=F(y)
    E,S,R=(sorted({k[i] for k in cells}) for i in range(3))
    if min(map(len,(E,S,R)))<2 or len(cells)!=len(E)*len(S)*len(R): raise ValueError('incomplete')
    mu={(e,s):mean([cells[e,s,r] for r in R]) for e,s in product(E,S)}
    center={s:mean([mu[e,s] for e in E]) for s in S}
    within=mean([(y-mu[e,s])**2 for (e,s,r),y in cells.items()])
    between=mean([(mu[e,s]-center[s])**2 for e,s in mu])
    total=mean([(y-center[s])**2 for (e,s,r),y in cells.items()])
    assert within+between==total
    return within,between,total
def main():
    rows=[(e,s,r,3*s+2*e+r) for e,s,r in product((-1,1),(-1,1),(-1,1))]
    assert metrics(rows)==(1,4,5)
    assert metrics([(str(-e),s,r,y+80*s) for e,s,r,y in reversed(rows)])==(1,4,5)
    assert metrics([(e,s,r,y-2*e) for e,s,r,y in rows])==(1,0,1)
    assert metrics([(e,s,r,y-r) for e,s,r,y in rows])==(0,4,4)
    assert metrics([(e,s,r,3*s+2*e*s+r) for e,s,r,y in rows])==(1,4,5)
    for bad,tag in [(rows[:-1],'incomplete'),(rows+rows[:1],'duplicate')]:
        try: metrics(bad)
        except ValueError as err: assert str(err)==tag
        else: raise AssertionError(tag)
    print('balanced synthetic panel: within=1 between=4 total=5; controls passed')
if __name__=='__main__': main()
