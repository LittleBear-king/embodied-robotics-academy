"""Finite, synthetic hinge witnesses; no real camera, material or robot."""
from fractions import Fraction as F
from math import atan2, pi
import numpy as np

A=(0,0,0)
B=(2,0,0)
LEFT=(0,-1,0)

def exact_axial(left, right):
    """Independent x-aligned paper oracle; second/third components suffice."""
    y,z=-left[1],-left[2]
    v,w=right[1],right[2]
    squared=(y*y+z*z)*(v*v+w*w)
    if not squared:
        return None
    return F(y*v+z*w),F(y*w-z*v)

def fold(a,b,left,right):
    a,b,left,right=map(lambda p: np.asarray(p,dtype=float),(a,b,left,right))
    t=b-a
    norm=float(np.linalg.norm(t))
    if norm<=1e-12:
        return "axis-missing",None
    t=t/norm
    l=-(left-a)
    r=right-a
    l=l-t*np.dot(l,t)
    r=r-t*np.dot(r,t)
    if min(np.linalg.norm(l), np.linalg.norm(r))<=1e-12:
        return "witness-missing",None
    l,r=l/np.linalg.norm(l),r/np.linalg.norm(r)
    c=float(np.dot(l,r))
    s=float(np.dot(t,np.cross(l,r)))
    if c<0 and abs(s)<=1e-12:
        return "branch-boundary",None
    return "defined",atan2(s,c)

def check(ok,label):
    if not ok:
        raise RuntimeError(label)

def close(x,y):
    return abs(x-y)<1e-12

def permute(p):
    return p[2]+4,p[0]-7,p[1]+9

def main():
    expected=(
        ("flat",(0,2,0),0),
        ("forward",(1,0,2),pi/2),
        ("reverse",(0,0,-2),-pi/2),
        ("oblique",(4,3,4),atan2(4,3)),
    )
    for label,r,angle in expected:
        status,num=fold(A,B,LEFT,r)
        d,s=exact_axial(LEFT,r)
        check(status=="defined" and close(num,angle) and close(num,atan2(float(s),float(d))),label)
        moved=fold(*map(permute,(A,B,LEFT,r)))
        check(moved[0]=="defined" and close(moved[1],angle),label+" transform")
    check(fold(B,A,LEFT,(0,0,2))==("defined",-pi/2),"axis orientation")
    check(fold(A,A,LEFT,(0,0,2))[0]=="axis-missing","zero axis")
    check(fold(A,B,LEFT,(3,0,0))[0]=="witness-missing","zero projection")
    check(fold(A,B,LEFT,(0,-1,0))[0]=="branch-boundary","opposed")
    plus=fold(A,B,LEFT,(0,-100,1))[1]
    minus=fold(A,B,LEFT,(0,-100,-1))[1]
    wrapped=atan2(np.sin(plus-minus),np.cos(plus-minus))
    check(abs(plus-minus)>6 and abs(wrapped)<0.021,"circular distance")
    print("4 signed fixtures, 4 proper-frame controls, 5 axis/witness/branch controls")
    print("synthetic endpoints only; no material-model or hardware claims")
if __name__=="__main__":
    main()
