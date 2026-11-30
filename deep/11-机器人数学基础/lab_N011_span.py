#!/usr/bin/env python3
"""N011 mathematical examples, rational and entirely synthetic."""
from fractions import Fraction as Q

def vadd(a,b):
    if len(a)!=len(b): raise ValueError("unlike dimensions")
    return tuple(Q(x)+Q(y) for x,y in zip(a,b))

def scl(k,p): return tuple(Q(k)*Q(x) for x in p)
def eqplane(p):
    x,y,z=map(Q,p)
    return z==2*x-y

def affineplane(p):
    x,y,z=map(Q,p)
    return z==2*x-y+1

def cone(p):
    fx,fz=map(Q,p)
    return fz>=0 and abs(fx)<=fz/2

def main():
    v=(1,0,2);w=(0,1,-1)
    assert eqplane(v) and eqplane(w)
    assert vadd(scl(3,v),scl(-2,w))==(3,-2,8)
    assert eqplane(vadd(scl(3,v),scl(-2,w))) and eqplane((0,0,0))
    assert affineplane((1,0,3)) and affineplane((0,1,0))
    assert not affineplane((0,0,0))
    assert not affineplane(vadd((1,0,3),(0,1,0)))
    assert eqplane((1,-1,3))
    print("PASS linear closure, affine zero counterexample and difference in the direction space")
    a=(1,2);b=(-1,3)
    assert cone(a) and cone(b) and cone(vadd(a,b)) and cone(scl(Q(3,2),a))
    assert not cone(scl(-1,a)) and cone((0,0))
    print("PASS a unilateral friction cone is not a real vector subspace")
    v=(1,1,0);w=(0,1,1)
    coef=(Q(2),Q(-1))
    got=vadd(scl(coef[0],v),scl(coef[1],w))
    assert got==(2,1,-1)
    for q in [got,(2,2,-1)]:
        a,c=q[0],q[2]
        predicted=vadd(scl(a,v),scl(c,w))
        assert (predicted==q)==(q[1]==q[0]+q[2])
    try: vadd((1,2),(1,2,3))
    except ValueError: pass
    else: raise AssertionError("bad shape accepted")
    print("PASS span membership with an exact witness; refusal of unmatched dimension")
if __name__=="__main__": main()
