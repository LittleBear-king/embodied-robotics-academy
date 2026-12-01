"""Symmetric two-link loop closure; offline standard library only."""
from fractions import Fraction as F
from math import sqrt,isclose

P=(F(6),F(3),F(4))
V=(F(1),F(1,2),F(-3,8))

def residual(a,x,y):
    return x*x+y*y-25,(x-a)**2+y*y-25

def jac(a,x,y):
    return ((0,2*x,2*y),(-2*(x-a),2*(x-a),2*y))

def mul(j,h):
    return tuple(sum(x*y for x,y in zip(row,h,strict=True)) for row in j)

def upper(a):
    if not 0<a<10:
        raise ValueError("outside simple upper branch")
    return a/2,sqrt(25-a*a/4)

def update(p,v,h):
    return tuple(x+h*d for x,d in zip(p,v,strict=True))

def run():
    a,x,y=P
    assert residual(*P)==(0,0)
    j=jac(*P)
    assert j==((0,6,8),(6,-6,8))
    assert j[0][1]*j[1][2]-j[0][2]*j[1][1]==96
    assert mul(j,V)==(0,0)
    print("PASS exact closure, passive nonzero pivot and signed tangent")
    for h in [F(1,4),F(1,8),F(1,16)]:
        val=residual(*update(P,V,h))
        assert val==(F(25,64)*h*h,)*2
        assert residual(*update(P,V,h/2))==tuple(z/4 for z in val)
        assert residual(*update(P,(1,0,0),h))[1]==6*h+h*h
    print("PASS tangent straight step closes only to first order")
    for h in [.01,.005,.0025]:
        pp,pm=upper(6+h),upper(6-h)
        tangent=tuple((v-u)/(2*h) for u,v in zip(pm,pp,strict=True))
        assert isclose(tangent[0],.5,abs_tol=1e-12)
        assert abs(tangent[1]+.375)<h*h
        for aa,pos in [(6+h,pp),(6-h,pm)]:
            assert max(map(abs,residual(aa,*pos)))<1e-13
    print("PASS independent exact geometry and actual path derivative")
    assert residual(6,3,-4)==(0,0)
    assert mul(jac(6,3,-4),(1,F(1,2),F(3,8)))==(0,0)
    print("PASS two branches, different passive velocity signs")
    j10=jac(10,5,0)
    assert mul(j10,(0,0,1))==(0,0)
    assert j10[0][1]==10 and j10[1][0]==10 and j10[1][1]==-10
    assert residual(10,5,F(1,8))==(F(1,64),)*2
    # At the endpoint choose y as the local parameter instead.
    yy=F(1,4)
    xx=sqrt(25-yy*yy)
    assert max(map(abs,residual(2*xx,xx,yy)))<1e-13
    assert 2*xx<10
    print("PASS passive-coordinate failure is not full-constraint rank loss")
    assert residual(0,3,4)==(0,0)==residual(0,0,5)
    assert mul(jac(0,0,5),(1,0,0))==(0,0)
    assert residual(F(1,8),0,5)==(0,F(1,64))
    for aa in [0,10,11]:
        try:
            upper(aa)
        except ValueError:
            continue
        raise AssertionError("invalid simple branch")
    print("PASS distinguish coincident anchors, endpoint and no real closure")
if __name__=="__main__":
    run()

