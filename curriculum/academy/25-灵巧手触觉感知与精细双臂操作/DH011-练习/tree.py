"""Fictional 3D point replay on a small palm/digit tree; no hardware."""
from itertools import product
from math import pi
import numpy as np
from scipy.spatial.transform import Rotation

A=(("z",(1,0,0)),("y",(2,0,0)))
B=(("x",(0,2,0)),("z",(1,0,0)))
POINT=(1,1,1)
EPS=1e-12

def quarter(p,axis,n):
    x,y,z=p
    for _ in range(n%4):
        if axis=="x":
            x,y,z=x,-z,y
        elif axis=="y":
            x,y,z=z,y,-x
        elif axis=="z":
            x,y,z=-y,x,z
        else:
            raise ValueError(axis)
    return x,y,z

def translation(p,v):
    return tuple(x+y for x,y in zip(p,v))

def chain(tree,qs,p):
    if len(tree)!=len(qs):
        raise ValueError("arm branch size")
    for (axis,offset),n in reversed(tuple(zip(tree,qs))):
        p=translation(quarter(p,axis,n),offset)
    return p

def dense(tree,qs,p):
    if len(tree)!=len(qs):
        raise ValueError("arm branch size")
    t=np.eye(4)
    axes={"x":(1,0,0),"y":(0,1,0),"z":(0,0,1)}
    for (axis,offset),n in zip(tree,qs):
        step=np.eye(4)
        step[:3,:3]=Rotation.from_rotvec(np.array(axes[axis])*(n*pi/2)).as_matrix()
        step[:3,3]=offset
        t=t@step
    return tuple((t@(*p,1))[:3])

def check(ok,label):
    if not ok:
        raise RuntimeError(label)

def main():
    p=(("z",(4,3,2)),)
    check(chain(p+A,(0,0,0),POINT)==(8,4,3),"A reference")
    check(chain(p+B,(0,0,0),POINT)==(6,6,3),"B reference")
    check(chain(p+A,(1,0,0),POINT)==(3,7,3),"palm rotation affects A")
    check(chain(p+B,(1,0,0),POINT)==(1,5,3),"palm rotation affects B")
    before=(chain(p+A,(0,0,0),POINT),chain(p+B,(0,0,0),POINT))
    after=(chain(p+A,(0,1,0),POINT),chain(p+B,(0,0,0),POINT))
    check(before[0]!=after[0] and before[1]==after[1],"branch isolation")
    check(chain(p+A,(0,1,1),POINT)!=chain(p+A[::-1],(0,1,1),POINT),"noncommuting")
    total=0
    for tree in (p+A,p+B):
        for qs in product(range(4),repeat=3):
            for mark in ((0,0,0),POINT,(0,2,-1)):
                check(np.allclose(chain(tree,qs,mark),dense(tree,qs,mark),rtol=0,atol=EPS),
                      ("point check",tree,qs,mark))
                total+=1
    print(f"{total} integer/SciPy cross-checks; 6 controls; synthetic tree only")
if __name__=="__main__":
    main()
