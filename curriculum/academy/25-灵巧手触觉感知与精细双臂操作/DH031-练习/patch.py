"""Paper-only rectangle moments and point-surrogate witnesses."""
from itertools import product
from fractions import Fraction as Q
import json
import numpy as np

POLYS=((0,1,0,0,0,0),(0,0,0,1,0,0),
       (1,2,-1,3,-2,1),(2,0,0,0,2,0))

def exact(rect,p):
    x,y,a,b=map(Q,rect)
    c0,cx,cy,cxx,cxy,cyy=p
    return c0+cx*x+cy*y+cxx*(x*x+a*a/3)+cxy*x*y+cyy*(y*y+b*b/3)

def numeric(rect,p):
    x,y,a,b=rect
    nodes,weights=np.polynomial.legendre.leggauss(2)
    u=x+a*nodes[:,None]
    v=y+b*nodes[None,:]
    c0,cx,cy,cxx,cxy,cyy=p
    return (weights @ (c0+cx*u+cy*v+cxx*u*u+cxy*u*v+cyy*v*v) @ weights)/4

def check(ok,label):
    if not ok: raise RuntimeError(label)

def main():
    n=0
    for x,y,a,b,p in product(range(-2,3),range(-2,3),range(1,4),range(1,4),POLYS):
        r=(x,y,a,b)
        check(np.allclose(float(exact(r,p)),numeric(r,p),rtol=0,atol=1e-12),'quadrature')
        n+=1
    r=(0,0,2,1)
    check(exact(r,(1,2,3,0,0,0))==1,'affine equivalence')
    check(exact(r,(0,0,0,1,0,0))==Q(4,3),'horizontal quadratic')
    check(exact(r,(0,0,0,0,0,1))==Q(1,3),'vertical quadratic')
    check(exact(r,(0,0,0,0,1,0))==0,'symmetry')
    check(exact((0,0,1,2),(0,0,0,1,0,0))!=exact(r,(0,0,0,1,0,0)),'same area different moment')
    check(exact((3,0,2,1),(9,-6,0,1,0,0))==Q(4,3),'central variance unchanged')
    print(json.dumps({'pairs':n,'controls':6,'variance':['4/3','1/3']},sort_keys=True))

if __name__=='__main__': main()
