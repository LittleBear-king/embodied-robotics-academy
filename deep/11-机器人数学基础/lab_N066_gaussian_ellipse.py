"""Offline Gaussian ellipse and affine covariance checks, no random input."""
from math import exp,log,sqrt,atan2,cos,sin,isclose,erf
from fractions import Fraction as F

SIG=((5,4),(4,5))
MU=(2,1)

def transpose(a):return tuple(zip(*a,strict=True))
def mul(a,b):return tuple(tuple(sum(u*v for u,v in zip(row,col,strict=True))
                                for col in transpose(b)) for row in a)
def mv(a,x):return tuple(row[0] for row in mul(a,tuple((u,) for u in x)))
def cov_transform(a,s):return mul(mul(a,s),transpose(a))
def mahal_sq(x):
    a,b=x
    return (5*a*a-8*a*b+5*b*b)/9

def run():
    assert cov_transform(((2,1),(1,2)),((1,0),(0,1)))==SIG
    assert mahal_sq((F(2),F(1)))==1
    assert mv(SIG,(1,1))==(9,9)
    assert mv(SIG,(1,-1))==(1,-1)
    assert mahal_sq((F(3,2),F(3,2)))==F(1,2)
    assert mahal_sq((F(1,2),F(-1,2)))==F(1,2)
    print("PASS hand principal axes, lengths and quadratic form")
    a=((1,1),(1,-1))
    assert tuple(u+v for u,v in zip(mv(a,MU),(1,-2),strict=True))==(4,-1)
    assert cov_transform(a,SIG)==((18,0),(0,2))
    assert cov_transform(((1,1),(0,0)),SIG)==((18,0),(0,0))
    print("PASS affine mean, covariance and rank-losing projection")
    a=((2,0),(0,1))
    s=cov_transform(a,SIG)
    assert s==((20,8),(8,5))
    theta=atan2(16,15)/2
    u=(cos(theta),sin(theta))
    lam=(25+sqrt(481))/2
    assert all(isclose(a,b,abs_tol=1e-12) for a,b in zip(mv(s,u),(lam*u[0],lam*u[1]),strict=True))
    assert theta!=atan2(1,1) and abs(theta-.409)<.01
    print("PASS unequal scaling rotates the new principal direction")
    c2=-2*log(.05)
    assert isclose(1-exp(-c2/2),.95)
    assert .39<1-exp(-.5)<.40
    assert .94<erf(1.96/sqrt(2))<.96
    assert 1.96**2<c2
    print("PASS joint ellipse mass differs from one-dimensional sigma intervals")
    raw=((5,4),(4,5))
    transformed=cov_transform(((100,0),(0,1)),raw)
    assert transformed==((50000,400),(400,5))
    assert F(4,5)==F(400,500)
    assert cov_transform(((0,1),(1,0)),raw)==raw
    assert cov_transform(((-1,0),(0,1)),raw)==((5,-4),(-4,5))
    print("PASS units, correlation and sign conventions vary as specified")
    alpha=F(3,2)
    v=(alpha,alpha)
    b=mv(((2,0),(0,1)),v)
    ss=((20,8),(8,5))
    assert (5*b[0]**2-16*b[0]*b[1]+20*b[1]**2)/36==mahal_sq(v)
    assert ss[0][0]*ss[1][1]-ss[0][1]**2==36
    print("PASS changing coordinates preserves Mahalanobis contour, not axes")
if __name__=="__main__":
    run()

