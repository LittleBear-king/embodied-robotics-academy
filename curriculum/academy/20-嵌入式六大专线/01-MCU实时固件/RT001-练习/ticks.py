"""Only synthetic integer counters. No system-clock, network, or device access."""
from dataclasses import dataclass

def natural(x, name):
    if type(x) is not int or x < 0:
        raise ValueError(name)
    return x

def setup(bits, a, b):
    if type(bits) is not int or not 1 <= bits <= 64:
        raise ValueError("bits must be 1..64")
    mod=1<<bits
    for x in (a,b):
        if natural(x,"sample") >= mod: raise ValueError("out-of-range sample")
    return mod,(b-a)%mod

def order(bits,a,b):
    """Serial relation only; no claim a packet's physical generation is later."""
    mod,d=setup(bits,a,b)
    return "equal-residue" if not d else "undefined-half" if 2*d==mod else "forward" if 2*d<mod else "backward"

@dataclass(frozen=True)
class Range:
    first: int | None
    last: int | None
    count: int

def elapsed(bits,a,b,lo,hi,*,same_epoch):
    """Find all d+kM in the inclusive physical increment bounds without enumeration."""
    if type(same_epoch) is not bool: raise ValueError("epoch flag")
    mod,d=setup(bits,a,b)
    natural(lo,"lo"); natural(hi,"hi")
    if lo>hi: raise ValueError("empty chronological bounds")
    if not same_epoch: raise ValueError("epoch not comparable")
    kmin=max(0,(lo-d+mod-1)//mod)
    kmax=(hi-d)//mod
    if kmin>kmax:return Range(None,None,0)
    return Range(d+kmin*mod,d+kmax*mod,kmax-kmin+1)

def age_verdict(bounds,maximum):
    natural(maximum,"maximum")
    if not bounds.count:return "inconsistent"
    if bounds.last <= maximum:return "within"
    if bounds.first > maximum:return "late"
    return "unknown"

def run():
    for name,b,lo,hi,lim in [
        ("single-wrap",4,0,15,4),("threshold-inclusive",4,0,15,10),
        ("alternate-history",4,0,300,10),("elapsed-vs-order",238,200,250,100),
        ("out-of-bounds",4,11,20,20),("same-residue",250,0,256,10),
        ("half",122,128,128,150)]:
        x=elapsed(8,250,b,lo,hi,same_epoch=True)
        print(name,order(8,250,b),x,age_verdict(x,lim))
if __name__=="__main__": run()
