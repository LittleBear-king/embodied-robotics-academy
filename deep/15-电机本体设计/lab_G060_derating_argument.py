"""Manufactured envelope demonstration. Never any production, setting, or rating."""
from fractions import Fraction as F
from math import exp,sqrt

CAP=F(3)
C=F(3,2)
BL=F(1,4)
K=F(1,2)

def waste(u):
    assert u>=0
    return BL+K*u*u

def bound_squared(r):
    if r is None:
        return None
    top=CAP/r-BL
    if top<0:
        return None
    return top/K

def conservative_cycle(r,u,on,off):
    a,b=exp(-on/(r*C)),exp(-off/(r*C))
    high,low=r*waste(u),r*BL
    lo=(b*(1-a)*high+(1-b)*low)/(1-a*b)
    return lo,a*lo+(1-a)*high,(1-a)*high

def recurrence(r,u,on,off):
    # Independent, exact propagation of each stage on a uniform small phase grid.
    h=F(1,64)
    y=0.
    for _ in range(120):
        for phase,(p,d) in enumerate(((waste(u),on),(BL,off))):
            n=int(d/h)
            assert n*h==d
            a=exp(-h/(r*C))
            for _ in range(n):
                y=a*y+(1-a)*r*p
            if phase==0:
                yp=y
    return y,yp

def main():
    assert bound_squared(F(2))==F(5,2)
    assert bound_squared(F(3))==F(3,2)
    assert bound_squared(None) is None
    for r in (F(2),F(3)):
        u=sqrt(bound_squared(r))
        assert abs(r*waste(u)-CAP)<1e-12
    for u in (F(3,2),F(2)):
        lo,peak,first=conservative_cycle(F(3),u,F(2),F(4))
        py=recurrence(F(3),u,F(2),F(4))
        assert abs(lo-py[0])<1e-12 and abs(peak-py[1])<1e-12
        if u==2:
            assert first<CAP<peak
        else:
            assert peak<CAP<F(3)*waste(u)
        print('synthetic condition',str(u),'cold first peak',round(first,6),'periodic peak',round(peak,6))
    print('PASS: continuous thermal-only hypotheses, exact phase recurrence, unknown boundary')
    print('No actual thermal limit, cooling arrangement, runtime or approval.')

if __name__=='__main__':
    main()
