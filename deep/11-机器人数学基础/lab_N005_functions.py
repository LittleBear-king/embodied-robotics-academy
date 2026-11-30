#!/usr/bin/env python3
"""Function and inverse concepts using synthetic joint records only."""
from dataclasses import dataclass
from fractions import Fraction as F

@dataclass(frozen=True)
class Affine:
    k:F
    b:F
    lo:F
    hi:F
    def __post_init__(self):
        if self.lo>self.hi:
            raise ValueError("invalid input domain")
    def image(self):
        return tuple(sorted((self.k*self.lo+self.b,self.k*self.hi+self.b)))
    def apply(self,x):
        x=F(x)
        if not self.lo<=x<=self.hi:
            raise ValueError("outside input domain")
        return self.k*x+self.b
    def inverse(self,y):
        y=F(y)
        if not self.k:
            raise ValueError("constant mapping is not inverted by this contract")
        return self._confirm((y-self.b)/self.k,y)
    def _confirm(self,x,y):
        if self.apply(x)!=y:
            raise AssertionError("no exact round trip in selected domain")
        return x

def clamp(x,lo,hi):
    if lo>hi:
        raise ValueError("inverted limits")
    return min(max(x,lo),hi)

def chain(x,stages):
    for stage in stages:
        x=stage.apply(x)
    return x

def decoder(raw,epoch,valid):
    if not valid or epoch!="ref-A" or raw is None:
        return None
    return Affine(F(1,20),F(-20),F(200),F(1000)).apply(raw)

def main():
    raw_to_a=Affine(F(1,20),F(-20),F(200),F(1000))
    a_to_b=Affine(F(-2),F(10),F(-5),F(25))
    assert raw_to_a.image()==(-10,30)
    assert a_to_b.image()==(-40,20)
    for raw,out in [(300,20),(500,0),(700,-20),(900,-40)]:
        assert chain(raw,(raw_to_a,a_to_b))==out
        assert raw_to_a.inverse(a_to_b.inverse(out))==raw
    for x in (200,1000):
        try:
            chain(x,(raw_to_a,a_to_b))
        except ValueError:
            continue
        raise AssertionError("an internal stage's domain was ignored")
    print("PASS affine inverse, constrained chain domain and reversed image")
    assert len({clamp(t,-5,25) for t in (25,27,30)})==1
    assert [x for x in range(-10,31) if clamp(x,-5,25)==24]==[24]
    assert [x for x in range(-10,31) if clamp(x,-5,25)==25]==list(range(25,31))
    print("PASS saturation endpoint has multiple preimages; interior can be recovered")
    assert decoder(400,"ref-A",True)==0
    assert decoder(400,"ref-B",True) is None
    assert decoder(None,"ref-A",False) is None
    assert decoder(400,"ref-A",True) is not None
    assert decoder(700,"ref-A",True)==15
    print("PASS zero vs unknown, versioned domain and valid nonzero control")
if __name__=="__main__": main()
