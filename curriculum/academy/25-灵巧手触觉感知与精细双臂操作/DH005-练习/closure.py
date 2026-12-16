"""Synthetic closure of two distance constraints, no construction dimensions."""
from fractions import Fraction as F
from math import sqrt
import numpy as np

def geometry(d,r,s):
    d,r,s=map(F,(d,r,s))
    if d<0 or r<=0 or s<=0:
        raise ValueError("nonnegative separation and positive radii required")
    if d==0:
        return ("infinite" if r==s else "empty"),None,None
    x=(d*d+r*r-s*s)/(2*d)
    yy=r*r-x*x
    return ("two" if yy>0 else "one" if yy==0 else "empty"),x,yy

def numeric_two(d,r,s):
    # Independent radical-axis equation uses Cartesian constraints.
    p=np.linalg.solve(np.array([[2*d,0.],[0.,1.]],dtype=float),
                      np.array([d*d+r*r-s*s,0.]))
    # Constant term of circle equation y*y + (x*x-r*r)=0.
    ys=np.roots([1.,0.,p[0]**2-r*r])
    return float(p[0]),tuple(sorted(float(y.real) for y in ys
                                   if abs(y.imag)<1e-10))

def residual(d,r,s,p):
    x,y=p
    return x*x+y*y-r*r,(x-d)**2+y*y-s*s

def jacobian(d,p):
    x,y=p
    return np.array([[2*x,2*y],[2*(x-d),2*y]],dtype=float)

def check(ok,label):
    if not ok:
        raise RuntimeError(label)

def main():
    fixtures=(
        (6,5,5,"two",F(3),F(16)),
        (4,5,3,"two",F(4),F(9)),
        (8,5,3,"one",F(5),F(0)),
        (2,5,3,"one",F(5),F(0)),
        (9,5,3,"empty",F(97,18),F(-1309,324)),
        (1,5,3,"empty",F(17,2),F(-189,4)),
        (0,5,5,"infinite",None,None),
        (0,5,3,"empty",None,None),
    )
    for d,r,s,state,x,yy in fixtures:
        check(geometry(d,r,s)==(state,x,yy),(d,r,s,state,x,yy))
        if state=="two":
            px,ys=numeric_two(d,r,s)
            expected=sqrt(yy)
            check(abs(px-float(x))<1e-10 and np.allclose(ys,[-expected,expected],atol=1e-10,rtol=0),"independent roots")
            for y in ys:
                check(max(map(abs,residual(d,r,s,(px,y))))<1e-10,"original equations")
                check(abs(np.linalg.det(jacobian(d,(px,y)))-4*d*y)<1e-9,"signed branch")
        if state=="one":
            check(residual(d,r,s,(x,0))==(0,0),"tangent residual")
            check(np.linalg.matrix_rank(jacobian(d,(float(x),0.)))==1,"tangent rank")
    # Rational near-tangent classification without declaring a measured tolerance.
    check(geometry(F(799,100),5,3)[0]=="two","inside near tangent")
    check(geometry(F(801,100),5,3)[0]=="empty","outside near tangent")
    check(residual(6,5,5,(F(3),F(0)))==(-16,-16),"radical axis is not enough")
    print("8 exact families, 2 independent numeric branch checks, near-tangent and residual controls")
if __name__=="__main__":
    main()
