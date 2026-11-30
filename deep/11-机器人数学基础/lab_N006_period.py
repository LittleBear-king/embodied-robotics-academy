#!/usr/bin/env python3
"""Synthetic period/angle and electrical versus output-shaft checks."""
from fractions import Fraction as F
from math import sin,cos,pi,atan2,isclose

def wrap(x,period=360):
    p=F(period)
    if p<=0: raise ValueError("period must be positive")
    return ((F(x)+p/2)%p)-p/2

def change(target,source,period=360,tie="negative"):
    p=F(period)
    y=wrap(F(target)-F(source),p)
    if y!=-p/2: return y
    if tie=="negative": return y
    if tie=="positive": return -y
    if tie=="both": return (y,-y)
    raise ValueError("tie needs an explicit valid policy")

def unwrap_steps(samples,max_increment,period=360):
    p=F(period); limit=F(max_increment)
    if not 0<=limit<p/2: raise ValueError("unique local branch requires < half-period bound")
    if not samples: return []
    y=[wrap(samples[0],p)]
    for prev,nxt in zip(samples,samples[1:]):
        d=change(nxt,prev,p)
        if abs(d)>limit: return None
        y.append(y[-1]+d)
    return y

def main():
    assert wrap(180)==-180 and wrap(-180)==-180
    assert wrap(721)==1 and wrap(-721)==-1
    assert change(1,359)==2 and change(359,1)==-2
    assert change(180,0,tie="both")==(-180,180)
    assert change(180,0,tie="positive")==180
    print("PASS bounded periodic angle, signed shortest path and half-turn policy")
    assert unwrap_steps([350,359,4,12],12)==[-10,-1,4,12]
    assert unwrap_steps([350,28],12) is None
    for dz in (180,181):
        try: unwrap_steps([0,45],dz)
        except ValueError: pass
        else: raise AssertionError("unsafe unwrap accepted")
    assert all(isclose(sin(x),sin(x+2*pi),abs_tol=1e-12)
               and isclose(cos(x),cos(x+2*pi),abs_tol=1e-12)
               for x in (-.2,0,pi/3,pi))
    theta0,theta1 = 359*pi/180,pi/180
    d=theta1-theta0
    assert isclose(atan2(sin(d),cos(d)),2*pi/180,abs_tol=1e-12)
    print("PASS continuous-branch rejection and radians via atan2")
    branches=[F(40+360*k,4) for k in range(4)]
    assert branches==[10,100,190,280]
    assert {wrap(4*x) for x in branches}=={40}
    # 7 pole pairs is a teaching example, not a lookup for every 2804 SKU.
    assert wrap(7*20+15)==155
    assert wrap(7*(20+360)+15)==155
    assert wrap(7*20+15)!=wrap(20+15)
    print("PASS 4:1 output ambiguity and seven-pole-pair electrical angle example")

if __name__=="__main__": main()
