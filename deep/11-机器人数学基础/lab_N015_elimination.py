#!/usr/bin/env python3
"""N015: rational row operations and one synthetic numerical contrast."""
from fractions import Fraction as Q

def rref_aug(A,b):
    B=[list(map(Q,r))+[Q(y)] for r,y in zip(A,b)]
    p=[];row=0;n=len(A[0])
    assert len(A)==len(b) and all(len(a)==n for a in A)
    for c in range(n):
        i=next((i for i in range(row,len(B)) if B[i][c]),None)
        if i is None: continue
        B[i],B[row]=B[row],B[i]
        h=B[row][c];B[row]=[x/h for x in B[row]]
        for j in range(len(B)):
            if j==row: continue
            f=B[j][c];B[j]=[x-f*y for x,y in zip(B[j],B[row])]
        p.append(c);row+=1
    impossible=any(not any(r[:-1]) and r[-1] for r in B)
    return B,p,"none" if impossible else "unique" if len(p)==n else "many"

def residual(A,x,b):
    return tuple(sum(u*v for u,v in zip(row,x))-v for row,v in zip(A,b))

def toy_float(pivot):
    M=[[1e-20,1.,1.],[1.,1.,2.]]
    if pivot: M=M[::-1]
    fac=M[1][0]/M[0][0]
    y=(M[1][2]-fac*M[0][2])/(M[1][1]-fac*M[0][1])
    x=(M[0][2]-M[0][1]*y)/M[0][0]
    return x,y

def main():
    A=[(0,1,1),(1,1,0),(0,0,1)]
    b=[4,3,2]
    R,p,status=rref_aug(A,b)
    assert status=="unique" and p==[0,1,2]
    x=tuple(row[-1] for row in R)
    assert x==(1,2,2) and residual(A,x,b)==(0,0,0)
    print("PASS first-column row swap and verification in original equations")
    B=[(1,1,0),(0,1,1),(2,2,0)]
    assert rref_aug(B,[4,6,9])[2]=="none"
    R,p,status=rref_aug(B,[4,6,8])
    assert status=="many" and p==[0,1]
    assert residual(B,(0,4,2),(4,6,8))==(0,0,0)
    assert residual(B,(2,2,4),(4,6,8))==(0,0,0)
    print("PASS contradiction differs from redundant consistent equation")
    assert toy_float(False)==(0.,1.)
    assert toy_float(True)==(1.,1.)
    A=[(Q("1e-20"),1),(1,1)]
    R,p,status=rref_aug(A,[1,2])
    assert status=="unique"
    assert residual(A,tuple(row[-1] for row in R),[1,2])==(0,0)
    print("PASS tiny-pivot float contrast with exact ground truth")
if __name__=="__main__": main()
