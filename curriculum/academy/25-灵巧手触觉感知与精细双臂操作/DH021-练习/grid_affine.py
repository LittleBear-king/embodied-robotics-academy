"""Fictional spreadsheet coordinate calibration only."""
from fractions import Fraction as Q
from itertools import product
import json
import numpy as np

ANCH=((0,0),(0,2),(2,0))
MAP=((Q(10),Q(-1),Q(3)),(Q(20),Q(2),Q(1,2)))

def det(a):
    (a,b,c),(d,e,f),(g,h,i)=a
    return a*(e*i-f*h)-b*(d*i-f*g)+c*(d*h-e*g)

def design(anchors):
    return tuple((1,r,c) for r,c in anchors)

def exact(anchors,obs):
    a=design(anchors)
    d=det(a)
    if not d: raise ValueError('singular anchors')
    return tuple(tuple(Q(det(tuple(tuple(z[i] if j==k else a[i][j]
                                        for j in range(3)) for i in range(3))),d)
                       for k in range(3)) for z in zip(*obs,strict=True))

def apply(mapping,p):
    r,c=p
    return tuple(t+x*r+y*c for t,x,y in mapping)

def check(ok,label):
    if not ok: raise RuntimeError(label)

def main():
    count=0
    for dr,dc,sign in product(range(-2,3),range(-2,3),(-1,1)):
        m=((MAP[0][0]+dr,MAP[0][1],sign*MAP[0][2]),
           (MAP[1][0]+dc,MAP[1][1],MAP[1][2]))
        anchors=tuple((r+dr,c+dc) for r,c in ANCH)
        obs=[apply(m,p) for p in anchors]
        fit=exact(anchors,obs)
        lib=np.linalg.solve(np.asarray(design(anchors),dtype=float),np.asarray(obs,dtype=float)).T
        check(fit==m,'exact recovery')
        check(np.allclose(lib,np.asarray(m,dtype=float),rtol=0,atol=1e-12),'numeric fit')
        for r,c in product(range(-2,3),repeat=2):
            check(np.allclose(lib@[1,r,c],apply_float(m,(r,c)),rtol=0,atol=1e-12),'held-out')
            count+=1
    obs=[apply(MAP,p) for p in ANCH]
    check(exact(ANCH,obs)==MAP,'anchors')
    try:
        exact(((0,0),(1,1),(2,2)),obs)
    except ValueError:
        pass
    else:
        raise RuntimeError('collinear anchors')
    check(apply(MAP,(1,2))!=apply(MAP,(2,1)),'swapped index')
    check(apply(MAP,(Q(1,2),Q(1,2)))==(Q(11),Q(85,4)),'center offset')
    bent=lambda r,c:(apply(MAP,(r,c))[0]+Q(r*c,2),apply(MAP,(r,c))[1])
    check([bent(*p) for p in ANCH]==obs and bent(1,1)!=apply(MAP,(1,1)),'model failure witness')
    check(apply(MAP,(3,0))==(7,26),'extrapolation label')
    print(json.dumps({'validation_pairs':count,'controls':6, 'det':det(design(ANCH))},sort_keys=True))

def apply_float(mapping,p):
    return np.asarray(apply(mapping,p),dtype=float)

if __name__=='__main__': main()
