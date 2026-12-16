"""Offline geometric witnesses on synthetic labeled points, never on hardware."""
from itertools import combinations
import numpy as np

T=((0,0),(4,0),(0,3),(2,1))

def distances(p):
    return tuple(sum((a-b)**2 for a,b in zip(p[i],p[j]))
                 for i,j in combinations(range(len(p)),2))

def signed_twice_area(p):
    a,b,c=p[:3]
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])

def moved(p):
    return tuple((7-y,2+x) for x,y in p)

def proper_pose(reference, observed, anchors):
    a=np.asarray(reference,dtype=float)[list(anchors)]
    b=np.asarray(observed,dtype=float)[list(anchors)]
    a0,b0=a.mean(0),b.mean(0)
    if np.linalg.matrix_rank(a-a0)<2 or np.linalg.matrix_rank(b-b0)<2:
        raise ValueError("collinear training triangle or insufficient support")
    u,_,vt=np.linalg.svd((a-a0).T@(b-b0))
    sign=np.linalg.det(vt.T@u.T)
    fix=np.diag([1.0,1.0 if sign>0 else -1.0])
    r=vt.T@fix@u.T
    prediction=(np.asarray(reference,dtype=float)-a0)@r.T+b0
    return r,np.linalg.norm(prediction-np.asarray(observed,dtype=float),axis=1)

def check(ok,label):
    if not ok:
        raise RuntimeError(label)

def main():
    origin=moved(T)
    displaced=moved(T[:-1]+((3,1),))
    mirror=moved(tuple((-x,y) for x,y in T))
    scaled=moved(tuple((2*x,2*y) for x,y in T))
    a=(0,1,2)
    r,e=proper_pose(T,origin,a)
    check(np.linalg.det(r)>0 and max(e)<1e-12,"proper baseline")
    check(distances(T)==distances(origin) and signed_twice_area(T)==signed_twice_area(origin),"exact invariants")
    _,e=proper_pose(T,displaced,a)
    check(max(e[:3])<1e-12 and abs(float(e[3])-1)<1e-12,"held-out")
    check(distances(origin)!=distances(displaced),"changed distance")
    _,leaky=proper_pose(T,displaced,(0,1,2,3))
    check(leaky[3]<e[3] and max(leaky[:3])>0.1,"fit/witness split")
    r,e=proper_pose(T,mirror,a)
    check(distances(T)==distances(mirror) and signed_twice_area(mirror)==-signed_twice_area(T),"mirror exact")
    check(np.linalg.det(r)>0 and max(e[:3])>0.1,"mirror numerical")
    check(distances(scaled)==tuple(4*q for q in distances(T)),"scale")
    try:
        proper_pose(((0,0),(1,0),(2,0),(1,1)),origin,a)
    except ValueError:
        pass
    else:
        raise RuntimeError("collinear baseline")
    p=tuple((x,y,0) for x,y in T)
    q=p[:-1]+((2,1,1),)
    check(tuple(r[:2] for r in p)==tuple(r[:2] for r in q)
          and distances(p)!=distances(q),"projection ambiguity")
    print("10 offline controls passed; held-out displacement=1 paper unit")
    print("mirror, scale and hidden depth are distinct hypotheses, all synthetic")
if __name__=="__main__":
    main()
