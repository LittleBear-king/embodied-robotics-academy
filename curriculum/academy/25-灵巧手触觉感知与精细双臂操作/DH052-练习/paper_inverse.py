from fractions import Fraction as F
from itertools import product

import numpy as np


def forward(left,r,start):
    out=[]
    previous=start
    for x in left:
        out.append(x+r*previous)
        previous=x
    return tuple(out)


def reverse(right,r,start):
    out=[]
    previous=start
    for y in right:
        previous=y-r*previous
        out.append(previous)
    return tuple(out)


def numeric(left,right,r,start):
    n=len(left)
    A=np.eye(n)
    A[np.arange(1,n),np.arange(n-1)]=float(r)
    edge=np.zeros(n)
    edge[0]=float(r*start)
    y=A@np.array(left,dtype=float)+edge
    x=np.linalg.solve(A,np.array(right,dtype=float)-edge)
    return y,x


def need(ok,name):
    if not ok:
        raise RuntimeError(name)


def main():
    count=0
    for r,start,left in product((F(-2),F(-1,2),F(0),F(1,2),F(1),F(2)),
                                (-1,0,1),product(range(-1,2),repeat=3)):
        right=forward(left,r,start)
        recovered=reverse(right,r,start)
        a,b=numeric(left,right,r,start)
        need(recovered==left,(r,start,left))
        need(np.allclose(a,np.array(right,dtype=float),rtol=0,atol=1e-12),"forward")
        need(np.allclose(b,np.array(left,dtype=float),rtol=0,atol=1e-12),"inverse")
        count+=1
    left=(2,4,6)
    r=F(1,2)
    right=forward(left,r,0)
    need(right==(2,5,8),"hand case")
    alt=reverse(right,r,1)
    need(tuple(x-y for x,y in zip(alt,left))==(-F(1,2),F(1,4),-F(1,8)),"boundary errors")
    need(forward(alt,r,1)==right,"alternate exact ledger")
    impulse=reverse((3,5,8),r,0)
    need(tuple(x-y for x,y in zip(impulse,left))==(1,-F(1,2),F(1,4)),"input errors")
    wrong=(right[0],right[1]-r*right[0],right[2]-r*right[1])
    need(wrong[:2]==left[:2] and wrong[2]!=left[2],"wrong memory")
    need(reverse(right,0,7)==reverse(right,0,0),"zero coefficient")
    need(reverse((0,0,0),2,1)==(-2,4,-8),"amplification")
    need(reverse(right,r,0)==left and reverse(right[1:],r,0)!=(4,6),"wrong epoch")
    print(f"paper only: {count} exact dictionaries and 8 fixed controls")
    print("rational recurrence and NumPy triangular system agree")


if __name__ == "__main__":
    main()
