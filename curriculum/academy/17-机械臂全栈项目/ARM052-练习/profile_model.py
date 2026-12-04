"""Exact scalar paper time law; no robot or external devices."""
from dataclasses import dataclass
from fractions import Fraction as Q
from math import isqrt

def exact(x):
    if type(x) not in (int,Q):
        raise ValueError("exact rational scalar required")
    return Q(x)

def root(x):
    p,q = isqrt(x.numerator),isqrt(x.denominator)
    if p*p != x.numerator or q*q != x.denominator:
        raise ValueError("irrational duration outside the teaching subset")
    return Q(p,q)

@dataclass(frozen=True)
class Profile:
    length: Q
    accel: Q
    cap: Q
    ramp: Q
    cruise: Q
    peak: Q
    kind: str

    @property
    def duration(self):
        return 2*self.ramp+self.cruise

    def state(self, t):
        t = exact(t)
        if not 0 <= t <= self.duration:
            raise ValueError("time outside the defined segment")
        if t <= self.ramp:
            return self.accel*t*t/2,self.accel*t
        if t <= self.ramp+self.cruise:
            return self.peak*self.ramp/2 + self.peak*(t-self.ramp),self.peak
        remaining = self.duration-t
        return self.length-self.accel*remaining*remaining/2,self.accel*remaining

def profile(length, accel, speed):
    d,a,v = map(exact,(length,accel,speed))
    if min(d,a,v) <= 0:
        raise ValueError("positive movement and limits required")
    threshold = v*v/a
    if d < threshold:
        r = root(d/a)
        return Profile(d,a,v,r,Q(0),a*r,"triangle")
    r = v/a
    c = (d-threshold)/v
    return Profile(d,a,v,r,c,v,"boundary" if c==0 else "trapezoid")
