"""Synthetic, normalized work maps. No parameters for physical actuation."""
from fractions import Fraction as F
import numpy as np

def s(q,kind):
    if kind in {"direct","tendon"}:
        return q
    if kind=="linkage":
        return 2*q-F(1,2)*q*q
    raise ValueError(kind)

def derivative(q,kind):
    if kind in {"direct","tendon"}:
        return F(1)
    if kind=="linkage":
        return 2-q
    raise ValueError(kind)

def tension(q,u):
    return 2*max(F(0),u-s(q,"tendon"))

def energy(q,u,kind,effort=F(2)):
    if kind=="tendon":
        return max(F(0),u-s(q,kind))**2
    return -effort*s(q,kind)

def exact(q,u,kind):
    return derivative(q,kind)*(tension(q,u) if kind=="tendon" else F(2))

def approximate(q,u,kind):
    q,u=np.float64(q),np.float64(u)
    h=np.float64(1e-5)
    def pot(x):
        v=x if kind!="linkage" else 2*x-x*x/2
        return np.maximum(0.,u-v)**2 if kind=="tendon" else -2*v
    return float(-(pot(q+h)-pot(q-h))/(2*h))

def check(ok,label):
    if not ok:
        raise RuntimeError(label)

def main():
    u=F(1,2)
    table=(
        ("direct",F(1,4),F(2)),
        ("linkage",F(1,4),F(7,2)),
        ("linkage",F(3,4),F(5,2)),
        ("tendon",F(1,4),F(1,2)),
        ("tendon",F(1,2),F(0)),
        ("tendon",F(3,4),F(0)),
    )
    for kind,q,target in table:
        check(exact(q,u,kind)==target,(kind,q,"exact"))
        check(abs(float(target)-approximate(q,u,kind))<1e-4,(kind,q,"gradient"))
    q0,q1=F(1,4),F(3,4)
    check(2*(s(q1,"linkage")-s(q0,"linkage"))==F(3,2),"known linkage work")
    check(energy(q0,u,"tendon")-energy(q1,u,"tendon")==F(1,16),"stored energy release")
    check(derivative(F(2),"linkage")==0 and exact(F(2),u,"linkage")==0,"isolated degenerate map case")
    check(tension(F(3,4),u)==0 and 2*(u-F(3,4))<0,"unilateral guard")
    print("6 exact/finite-difference cases; 4 work, slack, and degeneracy controls")
if __name__=="__main__":
    main()
