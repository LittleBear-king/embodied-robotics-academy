"""Offline planar angle interpolation and quaternion sign illustration."""
from fractions import Fraction as F
from math import sqrt,acos,sin
from pathlib import Path
import json
P=Path(__file__).resolve().parent
def wrapped(x):
    return (F(x)+180)%360-180
def scalar_pair(a,b,t):
    t=F(t)
    if not 0<=t<=1: raise ValueError("sample outside segment")
    d=wrapped(F(b)-F(a))
    return (1-t)*F(a)+t*F(b),wrapped(F(a)+t*d),abs(d)==180
def unit(q):
    if len(q)!=4:raise ValueError("four components required")
    z=sqrt(sum(x*x for x in q))
    if not z:raise ValueError("zero quaternion")
    return tuple(x/z for x in q)
def rotation_distance(q,r):
    a=abs(sum(x*y for x,y in zip(unit(q),unit(r))))
    return 2*acos(min(1,a))
def slerp(q,r,t):
    if not 0<=t<=1:raise ValueError("sample outside segment")
    q,r=unit(q),unit(r)
    a=sum(x*y for x,y in zip(q,r))
    if a<0:r=tuple(-x for x in r);a=-a
    if a>1-1e-8:return unit(tuple((1-t)*x+t*y for x,y in zip(q,r)))
    h=acos(a); k=sin(h)
    return tuple((sin((1-t)*h)*x+sin(t*h)*y)/k for x,y in zip(q,r))
def report():
    d=json.loads((P/"fixture.json").read_text(encoding="utf-8"))
    return [{"case":k,"samples":[[str(a),str(b),tie] for a,b,tie in (scalar_pair(x,y,t) for t in d["fractions"])]}
            for k,x,y in d["angles"]]
if __name__=="__main__":print(json.dumps(report(),indent=2))
