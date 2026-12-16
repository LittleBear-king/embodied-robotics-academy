"""Synthetic long-horizon record audit, no robot and no external dataset."""
from dataclasses import dataclass
from fractions import Fraction as F
import numpy as np
from scipy.stats import CensoredData, ecdf

@dataclass(frozen=True)
class Session:
    identity: str
    stop: int
    event: bool  # first modeled terminal event, otherwise right-censored

def bounds(rows, h):
    if not rows or h<1 or len({r.identity for r in rows})!=len(rows):
        raise ValueError("invalid population/horizon")
    if any(r.stop<1 for r in rows):
        raise ValueError("time is a positive integer tick")
    lo = hi = rlo = rhi = 0
    for r in rows:
        if r.event and r.stop<=h:
            lo+=1
            hi+=1
            rlo+=r.stop
            rhi+=r.stop
        elif not r.event and r.stop<h:
            hi+=1
            rlo+=r.stop+1
            rhi+=h
        else:
            rlo+=h
            rhi+=h
    n=len(rows)
    return (F(lo,n),F(hi,n)),(F(rlo,n),F(rhi,n))

def km_exact(rows,h):
    s=F(1)
    for t in sorted({r.stop for r in rows if r.stop<=h}):
        risk=sum(r.stop>=t for r in rows)
        events=sum(r.stop==t and r.event for r in rows)
        s*=F(risk-events,risk)
    return s

def km_scipy(rows,h):
    cd=CensoredData(uncensored=[r.stop for r in rows if r.event],
                    right=[r.stop for r in rows if not r.event])
    return float(np.asarray(ecdf(cd).sf.evaluate([h]))[0])

def check(ok,label):
    if not ok:
        raise RuntimeError(label)

def main():
    a,b,c,d,e=(Session("a",2,True),Session("b",4,False),Session("c",5,True),
               Session("d",8,True),Session("e",8,False))
    rows=(a,b,c,d,e)
    check(bounds(rows,8)==((F(3,5),F(4,5)),(F(28,5),F(31,5))),"main bounds")
    check(km_exact(rows,8)==F(4,15),"main KM")
    check(bounds(rows[::-1],8)==bounds(rows,8),"order bounds")
    check(km_exact(rows[::-1],8)==km_exact(rows,8),"order KM")
    check(bounds((Session("late",9,True),),8)==((0,0),(8,8)),"late")
    check(bounds((Session("last",8,False),),8)==((0,0),(8,8)),"last")
    check(bounds((Session("early",7,False),),8)==((0,1),(8,8)),"one tick early")
    try:
        bounds((a,a),8)
    except ValueError:
        pass
    else:
        raise RuntimeError("duplicate session not rejected")
    for h in (1,2,4,5,8):
        check(abs(km_scipy(rows,h)-float(km_exact(rows,h)))<1e-12,("scipy",h))
    print("event fraction bounds=3/5..4/5; restricted duration=28/5..31/5 ticks")
    print("conditional product-limit survival=4/15; five cross-check horizons; synthetic")
if __name__=="__main__":
    main()
