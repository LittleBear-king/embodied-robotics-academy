"""Synthetic tabletop compatibility; no camera, tracking or control."""
from itertools import product
import numpy as np
from scipy.optimize import linear_sum_assignment

def inventory(rows,tags):
    if len(set(tags))!=len(tags) or not tags:
        raise ValueError("ambiguous inventory contract")
    rows=tuple(tuple(r) for r in rows)
    known=set(tags)
    if any(set(r)-known for r in rows):
        raise ValueError("unknown token")
    return rows,tuple(tags)

def exhaustive(rows,tags):
    rows,tags=inventory(rows,tags)
    valid=[p for p in product(*rows) if len(set(p))==len(p)]
    if not valid:
        return None
    return tuple(tuple(t for t in tags if any(p[i]==t for p in valid)) for i in range(len(rows)))

def solver(rows,tags):
    rows,tags=inventory(rows,tags)
    if len(rows)>len(tags):
        return None
    if not rows:
        return ()
    costs=np.array([[0 if t in r else 1 for t in tags] for r in rows])
    def feasible(c):
        row,col=linear_sum_assignment(c)
        return len(row)==len(rows) and int(c[row,col].sum())==0
    if not feasible(costs):
        return None
    result=[]
    for k,row in enumerate(rows):
        options=[]
        for j,t in enumerate(tags):
            if t not in row:
                continue
            pinned=costs.copy()
            pinned[k,:]=1
            pinned[k,j]=0
            if feasible(pinned):
                options.append(t)
        result.append(tuple(options))
    return tuple(result)

def check(ok,label):
    if not ok:
        raise RuntimeError(label)

def main():
    tags=("A","B","C")
    cases=(
        ("unique globally",(("A","B"),("B",)),(("A",),("B",))),
        ("ambiguous globally",(("A","B"),("A","B")),(("A","B"),("A","B"))),
        ("impossible despite nonempty rows",(("A",),("A",)),None),
        ("missing row has no matched mark",(),()),
        ("unaccounted label not necessary",(("A",),),(("A",),)),
        ("empty compatibility list",((),),None),
        ("capacity violation",(("A",),("B",),("C",),("C",)),None),
    )
    for label,rows,expected in cases:
        check(exhaustive(rows,tags)==solver(rows,tags)==expected,label)
    subsets=tuple(tuple(t for j,t in enumerate(tags) if m&(1<<j)) for m in range(8))
    n=0
    for rows in product(subsets,repeat=3):
        check(exhaustive(rows,tags)==solver(rows,tags),("all 3x3 compatibility matrices",rows))
        n+=1
    print(f"{len(cases)} worked examples, {n} finite 3x3 matrices, synthetic identities only")

if __name__=="__main__":
    main()
