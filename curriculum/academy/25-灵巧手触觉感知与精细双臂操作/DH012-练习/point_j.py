"""Synthetic 3D point derivatives; no live signals, controller, or hardware."""
from math import cos,sin,pi,sqrt
import numpy as np
from scipy.spatial.transform import Rotation

O=np.array((2.,1.,0.))
A=np.array((1.,0.,0.))
X=np.array((1.,1.,1.))
MID=np.array((0.,1.,1.))
Z=np.array((0.,0.,1.))
Y=np.array((0.,1.,0.))

def analytic(q,distal=True):
    c,s=cos(q[0]),sin(q[0])
    C,S=cos(q[1]),sin(q[1])
    R=np.array(((c,-s,0),(s,c,0),(0,0,1)))
    K=np.array(((C,0,S),(0,1,0),(-S,0,C)))
    p2=O+R@A
    p=p2+R@(K@X if distal else MID)
    return p,np.column_stack((np.cross(Z,p-O),np.cross(R@Y,p-p2) if distal else np.zeros(3)))

def pose_scipy(q,distal):
    aa=Rotation.from_rotvec(q[0]*Z)
    if distal:
        bb=Rotation.from_rotvec(q[1]*Y)
        local=bb.apply(X)
    else:
        local=MID
    return O+aa.apply(A+local)

def check(ok,label):
    if not ok:
        raise RuntimeError(label)

def main():
    p,J=analytic((0.,0.))
    check(np.allclose(p,(4,2,1),atol=1e-12,rtol=0),"paper point")
    check(np.array_equal(J,np.array([[-1.,1.],[2.,0.],[0.,-1.]])),"paper Jacobian")
    _,M=analytic((0.,0.),False)
    check(np.array_equal(M[:,1],np.zeros(3)),"outside ancestry")
    n=np.array((1.,0.,0.))
    v=J@np.array((2.,1.))
    relative=v-np.array((-1.,0.,0.))
    tangent=relative-n*np.dot(n,relative)
    check(np.array_equal(v,(-1.,4.,-1.)) and np.array_equal(tangent,(0.,4.,-1.)),"relative velocity")
    check(n@relative==0 and n@v==-1,"moving reference changes normal result")
    check(np.linalg.norm(J[:,0])>0 and np.allclose(J@np.array((0.,0.)),0),"zero rates")
    count=0
    h=1e-6
    for q in ((0.,0.),(pi/2,0.),(0.31,-0.68),(-0.8,0.91)):
        q=np.array(q)
        for d in (False,True):
            p,J=analytic(q,d)
            check(np.allclose(p,pose_scipy(q,d),rtol=0,atol=1e-12),"pose")
            for r in ((1.,0.),(0.,1.),(2.,-0.5)):
                r=np.array(r)
                f=(pose_scipy(q+h*r,d)-pose_scipy(q-h*r,d))/(2*h)
                check(np.allclose(J@r,f,rtol=0,atol=1e-8),"derivative")
                if d:
                    a=np.array((1.,2.,-1.))/sqrt(6.)
                    check(abs(a@(J@r)-a@f)<1e-8,"normal component")
                count+=1
    print(f"{count} analytic/numerical directional derivatives; 6 paper controls; synthetic only")
if __name__=="__main__":
    main()
