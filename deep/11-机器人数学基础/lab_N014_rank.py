#!/usr/bin/env python3
"""Exact rank/nullity cases. Entirely synthetic; no device IO."""
from fractions import Fraction as F

def mv(M,x):
    return tuple(sum(F(a)*F(b) for a,b in zip(row,x)) for row in M)

def row_reduce(M):
    A=[list(map(F,row)) for row in M]
    h,w=len(A),len(A[0]); done=0;piv=[]
    assert all(len(row)==w for row in A)
    for c in range(w):
        k=next((i for i in range(done,h) if A[i][c]),None)
        if k is None: continue
        A[done],A[k]=A[k],A[done]
        scale=A[done][c]
        A[done]=[v/scale for v in A[done]]
        for i in range(h):
            if i!=done:
                coef=A[i][c]
                A[i]=[v-coef*u for v,u in zip(A[i],A[done])]
        done+=1;piv.append(c)
    return A,piv

def kernel(M):
    A,piv=row_reduce(M)
    width=len(M[0]); seq=[]
    for c in range(width):
        if c in piv: continue
        v=[F(0)]*width
        v[c]=F(1)
        for r,i in enumerate(piv):
            v[i]=-A[r][c]
        seq.append(tuple(v))
    return seq

def main():
    P=((1,0,1),(0,1,0))
    _,piv=row_reduce(P)
    assert len(piv)==2 and kernel(P)==[(-1,0,1)]
    assert mv(P,(1,2,3))==mv(P,(2,2,2))==(4,2)
    assert all(mv(P,x)==(0,0) for x in kernel(P))
    assert len(piv)+len(kernel(P))==3
    print("PASS two retained degrees, one lost direction and equivalent inputs")
    M=((1,0,1),(0,1,0),(2,0,2))
    assert len(row_reduce(M)[1])==2 and kernel(M)==kernel(P)
    y=mv(M,(2,0,3));assert y==(5,0,10)
    excluded=(5,0,11)
    assert excluded[2]!=2*excluded[0]
    print("PASS redundant output imposes an image relation without adding information")
    S=((1,0,1),(0,1,0),(1,0,0))
    assert len(row_reduce(S)[1])==3 and kernel(S)==[]
    assert mv(S,(1,2,3))!=(mv(S,(2,2,2)))
    W=((1,0,1),(0,1,0),(1,0,F(101,100)))
    assert len(row_reduce(W)[1])==3
    base=mv(W,(2,0,3))
    shifted=tuple(x+(F(1,100) if i==2 else 0) for i,x in enumerate(base))
    assert shifted==mv(W,(1,0,4))
    print("PASS independent extra observation removes ambiguity, weak observation magnifies error")
if __name__=="__main__": main()
