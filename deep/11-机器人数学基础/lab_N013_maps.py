#!/usr/bin/env python3
"""Exact instance checks for linear maps. Synthetic and no external IO."""
from fractions import Fraction as F

def dot(a,b):
    assert len(a)==len(b)
    return sum((F(x)*F(y) for x,y in zip(a,b)),F(0))

def apply(m,v):
    return tuple(dot(row,v) for row in m)

def mult(a,b):
    cols=tuple(zip(*b))
    assert len(a[0])==len(b)
    return tuple(tuple(dot(r,c) for c in cols) for r in a)

def add(a,b):
    assert len(a)==len(b)
    return tuple(x+y for x,y in zip(a,b))

def main():
    # A in original standard input and standard output coordinates.
    A=((2,1),(-1,3))
    assert apply(A,(1,0))==(2,-1) and apply(A,(0,1))==(1,3)
    assert apply(A,(5,4))==(14,7)
    u,v=(2,1),(-1,3)
    assert apply(A,add(u,v))==add(apply(A,u),apply(A,v))
    affine=lambda v: add(apply(A,v),(1,-2))
    assert affine((0,0))!=(0,0)
    assert affine(add(u,v))!=add(affine(u),affine(v))
    print("PASS columns from image of basis and affine counterexample")
    
    P=((1,1),(0,1))
    Q=((1,0),(1,1))
    Qi=((1,0),(-1,1))
    B=mult(Qi,mult(A,P))
    assert B==((2,3),(-3,-1))
    coeff=(1,4); target=apply(B,coeff)
    assert target==(14,-7) and apply(Q,target)==apply(A,apply(P,coeff))==(14,7)
    assert apply(A,coeff)!=(14,7)
    print("PASS Q^-1 A P, input/output coordinates separately, and physical round trip")
    
    C=((1,0,1),(0,1,0))
    assert apply(C,(1,2,3))==apply(C,(2,2,2))==(4,2)
    assert apply(C,(1,0,-1))==(0,0)
    X=((1,1),(0,1));Y=((2,0),(0,1))
    z=(0,1)
    assert apply(mult(Y,X),z)==(2,1)
    assert apply(mult(X,Y),z)==(1,1)
    print("PASS non-injective observation and noncommuting composition")

if __name__=="__main__":
    main()
