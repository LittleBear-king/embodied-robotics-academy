"""Three synthetic phase samples. Does not ingest devices or drive motors."""
from dataclasses import dataclass
from fractions import Fraction as F
@dataclass(frozen=True)
class Sample:
    phase:str
    t:int
    value:F
    valid:bool=True

def estimate(samples,max_skew=0,zero_sum_certified=True):
    if max_skew<0: raise ValueError("negative allowance")
    d={}
    for x in samples:
        if x.phase not in 'abc' or len(x.phase)!=1 or x.phase in d:
            raise ValueError("invalid or duplicate phase")
        d[x.phase]=x
    if len(d)!=2 or not all(x.valid for x in d.values()):
        return 'missing',None
    if max(x.t for x in d.values())-min(x.t for x in d.values())>max_skew:
        return 'unaligned',None
    if not zero_sum_certified: return 'missing-assumption',None
    phase=next(iter(set('abc')-set(d)))
    return 'estimated',(phase,-sum(F(x.value) for x in d.values()))

def residual(samples):
    rows=list(samples)
    if len(rows)!=3 or set(x.phase for x in rows)!=set('abc') or len({x.t for x in rows})!=1 or not all(x.valid for x in rows):
        raise ValueError("independent complete synchronous triple required")
    return sum(F(x.value) for x in rows)
if __name__=='__main__':
    a,b,c=Sample('a',0,F(2)),Sample('b',0,F(-1)),Sample('c',0,F(-3,4))
    print(estimate([a,b]),residual([a,b,c]))
