"""Paper geometry of two links and a plane, never hardware or commands."""
from math import pi
import numpy as np

CARDINAL=((1,0),(0,1),(-1,0),(0,-1))
EPS=1e-12

def exact(q):
    a=CARDINAL[q[0]%4]
    b=CARDINAL[(q[0]+q[1])%4]
    return a,(a[0]+b[0],a[1]+b[1])

def numeric(q):
    angles=np.asarray([q[0],q[0]+q[1]])*(pi/2)
    u=np.column_stack((np.cos(angles),np.sin(angles)))
    return u[0],u.sum(axis=0)

def kind(a,b,n,h,atol=0):
    p=a[0]*n[0]+a[1]*n[1]-h
    q=b[0]*n[0]+b[1]*n[1]-h
    if min(p,q)<-atol:
        return "outside-allowed-halfspace"
    if abs(p)<=atol and abs(q)<=atol:
        return "whole-segment-on-boundary"
    if min(p,q)<=atol:
        return "endpoint-on-boundary"
    return "separate"

def check(ok,msg):
    if not ok:
        raise RuntimeError(msg)

def main():
    n=(0,1)
    a,t=exact((0,1))
    b,u=exact((1,-1))
    check(t==u==(1,1) and a!=b,"same tip different elbow")
    check(kind(a,t,n,0)=="endpoint-on-boundary","first distal")
    check(kind(b,u,n,0)=="separate","second distal")
    check(kind(*exact((0,0)),n,0)=="whole-segment-on-boundary","coincident")
    check(kind(*exact((-1,0)),n,0)=="outside-allowed-halfspace","penetrating")
    check(kind((3,-1),(3,2),n,0)=="outside-allowed-halfspace","crossing not accepted touching")
    check(kind((2,0),(2,0),n,0)=="whole-segment-on-boundary","degenerate represented point")
    count=0
    for i in range(4):
        for j in range(4):
            ex=exact((i,j))
            fl=numeric((i,j))
            check(np.allclose(ex,fl,atol=EPS,rtol=0),"coordinates")
            for normal in ((1,0),(-1,0),(0,1),(0,-1)):
                for offset in (-1,0,1):
                    check(kind(*ex,normal,offset)==kind(*fl,normal,offset,EPS),
                          ("support geometry",i,j,normal,offset))
                    count+=1
    print(f"7 paper controls, {count} exact/numerical classifications; no hardware")
if __name__=="__main__":
    main()
