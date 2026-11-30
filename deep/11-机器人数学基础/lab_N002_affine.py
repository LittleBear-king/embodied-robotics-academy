#!/usr/bin/env python3
"""Exact arithmetic for synthetic affine calibration. Paper data only."""
from dataclasses import dataclass
from fractions import Fraction as Q
from itertools import product

@dataclass(frozen=True)
class Map:
    k: Q
    b: Q
    lo: Q
    hi: Q

    def forward(self, raw):
        raw=Q(raw)
        if not self.lo<=raw<=self.hi:
            raise ValueError("raw coordinate outside validated interpolation domain")
        return self.k*raw+self.b

    def inverse(self, target):
        cand=(Q(target)-self.b)/self.k
        if self.forward(cand)!=Q(target):
            raise AssertionError("exact round trip failed")
        return cand

def fit(x0,y0,x1,y1):
    x0,y0,x1,y1=map(Q,(x0,y0,x1,y1))
    if x0==x1 or y0==y1:
        raise ValueError("two distinct x coordinates and nonzero invertible gain needed")
    k=(y1-y0)/(x1-x0)
    return Map(k,y0-k*x0,min(x0,x1),max(x0,x1))

def holdout(model, records, tolerance):
    residuals=[Q(ref)-model.forward(raw) for raw,ref in records]
    return residuals,all(abs(r)<=Q(tolerance) for r in residuals)

def relative_error(actual,reference):
    reference=Q(reference)
    return None if not reference else (Q(actual)-reference)/abs(reference)

def interior_interval(xa,xb,xlo,xhi,left_range,right_range):
    """Conservative box interval; exact fixed anchor x, unknown input inside range."""
    xa,xb,xlo,xhi=map(Q,(xa,xb,xlo,xhi))
    if not xa<=xlo<=xhi<=xb or xa==xb:
        raise ValueError("not a fixed-endpoint interpolation problem")
    lower_left,upper_left=map(Q,left_range)
    lower_right,upper_right=map(Q,right_range)
    if lower_left>upper_left or lower_right>upper_right:
        raise ValueError("inverted range")
    values=[]
    for x,a,b in product((xlo,xhi),(lower_left,upper_left),(lower_right,upper_right)):
        w=(x-xa)/(xb-xa)
        values.append((1-w)*a+w*b)
    return min(values),max(values)

def main():
    m=fit(200,-10,1000,30)
    assert (m.k,m.b,m.inverse(0),m.forward(700))==(Q(1,20),-20,400,15)
    assert (m.forward(200),m.forward(1000))==(-10,30)
    assert fit(1000,30,200,-10)==m
    inv=fit(200,25,700,-25)
    assert inv.k==Q(-1,10) and inv.inverse(5)==400
    for raw in (199,1001):
        try:
            m.forward(raw)
        except ValueError:
            pass
        else:
            raise AssertionError("out-of-domain accepted")
    for data in ((0,1,0,2),(0,1,2,1)):
        try:
            fit(*data)
        except ValueError:
            pass
        else:
            raise AssertionError("non-invertible data accepted")
    print("PASS two-point gain, zero, range, reversed direction and inverse")

    errors,ok=holdout(m,[(600,"10.8"),(800,"19.9")],"0.5")
    assert (errors,ok)==([Q(4,5),Q(-1,10)],False)
    assert relative_error("0.3",0) is None
    assert relative_error(21,20)==Q(1,20)
    assert (Q(44,100)-Q(40,100))*100==4
    assert relative_error(Q(44,100),Q(40,100))*100==10
    assert (Q(1)+Q(10,100))*(Q(1)-Q(10,100))==Q(99,100)
    print("PASS residual counterexample, undefined percent, percentage points and compound change")

    bounds=interior_interval(200,1000,596,604,("-10.25","-9.75"),("29.5","30.5"))
    assert bounds==(Q(7541,800),Q(8461,800))
    assert bounds[0]<Q(10)<bounds[1]
    assert not 2*m.forward(700)==2*(m.forward(700)-5)
    assert 2*(m.forward(700)-5)==Q(1,10)*700-50
    print("PASS exact interval enclosure and noncommuting scale/offset",bounds)

if __name__=="__main__":
    main()
