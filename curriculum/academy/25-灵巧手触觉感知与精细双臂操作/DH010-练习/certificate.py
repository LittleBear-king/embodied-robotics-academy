"""Synthetic proof coverage on finite paper cards, never a release criterion."""
from dataclasses import dataclass,replace
from itertools import combinations
import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

ALL=0b111
REV="P2"

@dataclass(frozen=True)
class Card:
    name:str
    revision:str
    active:bool
    claims:int

def admitted(cards):
    rows=tuple(sorted({c for c in cards if c.revision==REV and c.active},key=lambda p:p.name))
    if len({c.name for c in rows})!=len(rows) or any(c.claims<=0 or c.claims&~ALL for c in rows):
        raise ValueError("ambiguous or unknown paper claims")
    return rows

def cover(cards):
    mask=0
    for c in cards:
        mask|=c.claims
    return mask

def exhaustive(cards):
    seq=admitted(cards)
    every=[]
    for n in range(1,len(seq)+1):
        every.extend(tuple(c.name for c in group)
                     for group in combinations(seq,n) if cover(group)==ALL)
    if not every:
        return (),(),()
    best=tuple(x for x in every if len(x)==len(every[0]))
    return best,tuple(sorted(set.intersection(*(set(x) for x in best)))),tuple(
          sorted(set.intersection(*(set(x) for x in every))))

def optimization(cards):
    seq=admitted(cards)
    if not seq:
        return None
    a=np.asarray([[bool(c.claims&(1<<j)) for c in seq] for j in range(3)],float)
    n=len(seq)
    risk=milp(c=np.ones(n),integrality=np.ones(n),bounds=Bounds(np.zeros(n),np.ones(n)),
              constraints=LinearConstraint(a,np.ones(3),np.full(3,np.inf)))
    if risk.status==2:
        return None
    if not risk.success:
        raise RuntimeError(risk.message)
    selected=tuple(c for c,v in zip(seq,risk.x) if v>0.5)
    if cover(selected)!=ALL or abs(risk.fun-len(selected))>1e-8:
        raise RuntimeError("rounded answer did not cover all obligations")
    return len(selected)

def check(ok,label):
    if not ok:
        raise RuntimeError(label)

def main():
    m=Card("manifest",REV,True,1)
    x=Card("axes",REV,True,2)
    g=Card("geometry",REV,True,4)
    b=Card("bundle",REV,True,6)
    a=Card("atlas",REV,True,3)
    f=Card("full",REV,True,7)
    stale=replace(f,revision="P1")
    unreviewed=replace(f,active=False)
    cases=(
        ((m,x,g,b,a), (("atlas","bundle"),("atlas","geometry"),("bundle","manifest")),(),()),
        ((m,x,g,f), (("full",),),("full",),()),
        ((m,x,g,stale,unreviewed), (("axes","geometry","manifest"),),("axes","geometry","manifest"),("axes","geometry","manifest")),
        ((m,x,stale), (),(),()),
        ((stale,unreviewed), (),(),()),
    )
    for rows,best,optimal_essential,necessary in cases:
        got=exhaustive(rows)
        check(got==(best,optimal_essential,necessary),(rows,got))
        check(exhaustive(rows[::-1])==got,"input order")
        check(optimization(rows)==(len(best[0]) if best else None),"MILP objective")
    check(exhaustive((m,x,g,b,b))==exhaustive((m,x,g,b)),"exact retransmit")
    try:
        exhaustive((m,replace(m,claims=2),g))
    except ValueError:
        pass
    else:
        raise RuntimeError("conflicting name not quarantined")
    print("5 synthetic evidence families, exact subsets versus HiGHS MILP, plus duplication controls")
if __name__=="__main__":
    main()
