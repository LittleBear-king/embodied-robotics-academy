"""Fictional paired observer accounting only."""
import argparse
from fractions import Fraction
from itertools import product

# pair, observed order, baseline duration, observed-mode duration, equal workload
ROWS=(("P","AB",100,108,True),("Q","BA",110,108,True),
      ("R","BA",120,118,True),("S","AB",130,138,True),
      ("T","AB",90,91,False),("U","BA",140,None,True))


def require(ok):
    if not ok:
        raise RuntimeError("synthetic check failed")


def bound(alo,ahi,blo,bhi):
    return blo-ahi,bhi-alo


def run():
    valid=[(order,b-a) for _,order,a,b,same in ROWS if same and b is not None]
    require(valid==[("AB",8),("BA",-2),("BA",-2),("AB",8)])
    require(Fraction(sum(d for _,d in valid),len(valid))==3)
    require([d for o,d in valid if o=="AB"]==[8,8])
    require([d for o,d in valid if o=="BA"]==[-2,-2])
    require(sum(d>5 for _,d in valid)==2)
    require(bound(100,102,106,109)==(4,9))
    intervals=tuple((l,h) for l in range(5) for h in range(l,5))
    n=0
    for (al,ah),(bl,bh) in product(intervals,repeat=2):
        worlds={b-a for a in range(al,ah+1) for b in range(bl,bh+1)}
        require(bound(al,ah,bl,bh)==(min(worlds),max(worlds)))
        n+=1
    require(n==225)
    return "LO069 offline: planned=6 paired=4 mismatch=1 no-result=1; AB=8/8 BA=-2/-2 balanced=3; per-pair over5=2; interval=[4,9]; grid=225"


if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--report",action="store_true",required=True)
    p.parse_args()
    print(run())
