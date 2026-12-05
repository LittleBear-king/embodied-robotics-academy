from dataclasses import dataclass
from fractions import Fraction as Q

@dataclass(frozen=True)
class Reading:
    key: str
    condition: str
    value: int | None

@dataclass(frozen=True)
class Metrics:
    scheduled: int
    available: int
    mean: Q | None
    centered_mean_square: Q | None
    sample_variance: Q | None
    signed_bias: tuple[Q,Q] | None
    mse: tuple[Q,Q] | None

def analyze(readings, condition, reference=None):
    rows=tuple(readings)
    if (not isinstance(condition,str) or not condition.strip()
        or (reference is not None and
            (not isinstance(reference,tuple) or len(reference)!=2
             or any(type(q) is not int for q in reference) or reference[0]>reference[1]))):
        raise ValueError('unproved paper reference or condition')
    seen=set()
    xs=[]
    for r in rows:
        if (not isinstance(r.key,str) or not r.key.strip() or r.key in seen
                or r.condition!=condition or (r.value is not None and type(r.value) is not int)):
            raise ValueError('invalid independent paper trial')
        seen.add(r.key)
        if r.value is not None:
            xs.append(r.value)
    n=len(xs)
    if not n:
        return Metrics(len(rows),0,None,None,None,None,None)
    m=Q(sum(xs),n)
    v=sum((x-m)**2 for x in xs)/n
    s=v*n/(n-1) if n>1 else None
    bias=mse=None
    if reference is not None:
        a,b=reference
        bias=(m-b,m-a)
        lo,hi=bias
        smallest=0 if lo<=0<=hi else min(lo**2,hi**2)
        mse=(v+smallest,v+max(lo**2,hi**2))
    return Metrics(len(rows),n,m,v,s,bias,mse)
