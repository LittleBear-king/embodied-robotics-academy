"""Offline modal stability witnesses for a two-scale synthetic ODE."""
from fractions import Fraction as F
from math import exp

def explicit(rate,h): return 1-rate*h
def midpoint(rate,h): return 1-rate*h+(rate*h)**2/2
def backward(rate,h): return 1/(1+rate*h)
def trapezoid(rate,h): return (1-rate*h/2)/(1+rate*h/2)

def run():
    h=F(1,20)
    assert exp(-1)<1 and 0<exp(-100)<1e-40
    assert explicit(1,h)==F(19,20) and explicit(100,h)==-4
    assert midpoint(100,h)==F(17,2)
    u=F(1)
    for expected in [-4,16,-64]:
        u=u+h*(-100*u)
        assert u==expected
    assert explicit(100,h)**20==4**20 and midpoint(100,h)**20>4**20
    print("PASS physically stable fast mode grows with coarse explicit steps")
    for method in [explicit,midpoint]:
        assert abs(method(100,F(19,1000)))<1
        assert abs(method(100,F(2,100)))==1
        assert abs(method(100,F(21,1000)))>1
    assert explicit(100,F(19,1000))<0<midpoint(100,F(19,1000))
    print("PASS strict stability boundary and sign alternation distinction")
    assert backward(100,h)==F(1,6) and trapezoid(100,h)==-F(3,7)
    assert backward(100,F(1))==F(1,101)
    assert trapezoid(100,F(1))==-F(49,51)
    assert abs(trapezoid(100,F(1)))>F(9,10)
    assert backward(100,h)>exp(-5)
    u=backward(100,h)
    assert u-1==h*(-100*u)
    print("PASS bounded implicit updates can still misrepresent fast transients")
    fast0=F(1,10**9)
    assert 0*explicit(100,h)**20==0
    assert fast0*explicit(100,h)**20>1000
    assert float(fast0)*exp(-100)<1e-40
    print("PASS hidden zero initial mode cannot certify stability under perturbations")
    for method in [explicit,midpoint,backward,trapezoid]:
        fine=F(1,200)
        value=method(100,fine)
        assert abs(value)<1
        assert (abs(float(value**200)-exp(-100)))<1e-30
    assert abs(float(backward(1,h)**20)-exp(-1))>.008
    print("PASS stable fine stepping and remaining slow-mode time error")
    for z in [complex(-1,1),complex(-1,2),complex(0,1)]:
        ee=1+z
        be=1/(1-z)
        assert abs(be)<1
        if z!=complex(-1,1):
            assert abs(ee)>1
    assert abs(1+complex(-1,1))==1
    print("PASS decay rate alone does not locate a complex stability point")
if __name__=="__main__":
    run()

