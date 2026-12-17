"""WM034 handwritten grid dots; exact identity and error bookkeeping only."""
from fractions import Fraction as Q
from itertools import product, combinations

def summary(expected, submitted):
    keys=set(expected)&set(submitted)
    count=len(keys)
    vec=tuple(sum(submitted[k][j]-expected[k][j] for k in keys) for j in (0,1))
    squared=sum(sum((u-v)**2 for u,v in zip(submitted[k],expected[k])) for k in keys)
    return Q(count,len(expected)),tuple(Q(v,count) for v in vec) if keys else None, Q(squared,count) if keys else None

def independent(expected, submitted):
    hits=0
    sums=[Q(0),Q(0)]
    sq=Q(0)
    for k, old in sorted(expected.items()):
        if k not in submitted:
            continue
        hits+=1
        new=tuple(submitted[k])
        for j,pair in enumerate(zip(new,old)):
            new_j,old_j=pair
            sums[j]+=new_j-old_j
            sq+=new_j**2+old_j**2-2*new_j*old_j
    return (Q(hits,len(expected)),tuple(s/hits for s in sums) if hits else None,sq/hits if hits else None)

def distances(d):
    return sorted(sum((u-v)**2 for u,v in zip(p,q)) for p,q in combinations(d.values(),2))

def require(ok):
    if not ok:
        raise RuntimeError("WM034 invariant failed")

def main():
    base={"origin":(Q(0),Q(0)),"east":(Q(1),Q(0)),"top":(Q(1),Q(3))}
    checks=0
    for keep in product((False,True),repeat=3):
        for a,b,s in product((1,-1),(1,-1),(Q(1,2),Q(1),Q(2))):
            for dx,dy in product((-1,0,1),repeat=2):
                got={k:(s*a*x+dx,s*b*y+dy) for (k,(x,y)),kkeep in zip(base.items(),keep) if kkeep}
                require(summary(base,got)==independent(base,got))
                checks+=1
    refl={k:(-x,y) for k,(x,y) in base.items()}
    require(distances(refl)==distances(base))
    require(summary(base,refl)==(Q(1),(Q(-4,3),Q(0)),Q(8,3)))
    require(summary(base,{"origin":base["origin"]})==(Q(1,3),(0,0),0))
    require(summary(base,{})==(0,None,None))
    print("keyed / independent analytic comparisons:",checks)
    print("reflection distance multiset unchanged; known-key residual:",summary(base,refl))
    print("origin-only coverage 1/3 despite vanishing residual")
if __name__=="__main__":
    main()
