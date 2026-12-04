"""Paper-only independent-axis time dilation; no I/O."""
from math import isqrt
from fractions import Fraction as Q
from dataclasses import dataclass

def exact(x):
    if type(x) not in (int,Q):
        raise ValueError("exact rational scalar required")
    return Q(x)

@dataclass(frozen=True)
class Axis:
    name: str
    q0: Q
    q1: Q
    a: Q
    v: Q

@dataclass(frozen=True)
class Span:
    axis: Axis
    ramp: Q
    cruise: Q

    @property
    def minimum(self):
        return 2*self.ramp+self.cruise

@dataclass(frozen=True)
class Schedule:
    lower: Q
    duration: Q
    critical: tuple
    spans: tuple

    def evaluate(self,t):
        t=exact(t)
        if not 0 <= t <= self.duration:
            raise ValueError("outside the paper schedule")
        state=[]
        for p in self.spans:
            axis=p.axis
            if not p.minimum:
                state.append((axis.name,axis.q0,Q(0)))
                continue
            k=p.minimum/self.duration
            local=t*k
            peak=axis.a*p.ramp
            length=abs(axis.q1-axis.q0)
            if local<=p.ramp:
                pos=axis.a*local*local/2
                speed=axis.a*local
            elif local<=p.ramp+p.cruise:
                pos=peak*p.ramp/2+peak*(local-p.ramp)
                speed=peak
            else:
                left=p.minimum-local
                pos=length-axis.a*left*left/2
                speed=axis.a*left
            sign=1 if axis.q1>axis.q0 else -1
            state.append((axis.name,axis.q0+sign*pos,sign*speed*k))
        return tuple(state)

def synchronize(rows,tick=None):
    if type(rows) is not tuple or not rows:
        raise ValueError("nonempty paper axis tuple required")
    if tick is not None:
        tick=exact(tick)
        if tick<=0:
            raise ValueError("positive terminal grid interval required")
    spans=[]
    seen=set()
    for row in rows:
        if type(row) is not Axis or type(row.name) is not str or not row.name or row.name in seen:
            raise ValueError("bad or repeated axis")
        seen.add(row.name)
        q0,q1,a,v=map(exact,(row.q0,row.q1,row.a,row.v))
        if a<=0 or v<=0:
            raise ValueError("positive caps required")
        length=abs(q1-q0)
        if not length:
            r=c=Q(0)
        elif length<v*v/a:
            z=length/a
            m,n=isqrt(z.numerator),isqrt(z.denominator)
            if Q(m*m,n*n)!=z:
                raise ValueError("irrational root outside exact teaching subset")
            r,c=Q(m,n),Q(0)
        else:
            r,c=v/a,(length-v*v/a)/v
        spans.append(Span(Axis(row.name,q0,q1,a,v),r,c))
    lower=max(p.minimum for p in spans)
    duration=lower
    if tick is not None:
        raw=lower/tick
        duration=((raw.numerator+raw.denominator-1)//raw.denominator)*tick
    return Schedule(lower,duration,tuple(p.axis.name for p in spans if lower and p.minimum==lower),tuple(spans))
