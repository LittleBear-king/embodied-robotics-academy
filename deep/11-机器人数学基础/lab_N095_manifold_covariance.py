from fractions import Fraction as Q
from math import hypot, sqrt


def tr(a):
    return tuple(zip(*a))


def mul(a,b):
    return tuple(tuple(sum(x*y for x,y in zip(r,c)) for c in tr(b)) for r in a)


def mv(a,b):
    return tuple(sum(x*y for x,y in zip(r,b)) for r in a)


def covariance(points):
    dims=len(points[0])
    count=len(points)
    means=tuple(sum(p[k] for p in points)/count for k in range(dims))
    centered=[tuple(x-y for x,y in zip(p,means)) for p in points]
    return means,tuple(tuple(sum(p[i]*p[j] for p in centered)/count
                             for j in range(dims)) for i in range(dims))


def main():
    q=Q
    x=(q(3,5),q(0),q(4,5))
    b=((q(4,5),q(0)),(q(0),q(1)),(q(-3,5),q(0)))
    assert sum(z*z for z in x)==1 and mv(tr(b),x)==(0,0)
    assert mul(tr(b),b)==((1,0),(0,1))
    print("PASS explicit tangent basis and normal orthogonality")
    samples=[(2*q(a), q(a,2)+3*q(c)) for a in (-1,1) for c in (-1,1)]
    _,cov=covariance(samples)
    assert cov==((4,1),(1,q(37,4)))
    emb=mul(mul(b,cov),tr(b))
    assert mv(emb,x)==(0,0,0)
    assert covariance([mv(b,a) for a in samples])[1]==emb
    print("PASS exact independent centered covariance and rank-deficient ambient normal")
    a=b[:2]
    _,c=covariance([mv(a,s) for s in samples])
    assert c==mul(mul(a,cov),tr(a))==((q(64,25),q(4,5)),(q(4,5),q(37,4)))
    assert c!=cov
    print("PASS same physical tangent cloud has different covariance in chart coordinates")
    # One-dimensional slice: gnomonic coordinates re-centered by tan(alpha)=3/4.
    offset=q(3,4)
    g=lambda u:(u-offset)/(1+offset*u)
    der=1+offset*offset
    assert der==q(25,16) and g(0)==-offset
    for eps in (q(1,10),q(1,100)):
        mean,cv=covariance([(g(-eps),),(g(eps),)])
        assert mean[0]!=g(0)
        assert abs(float(cv[0][0]/eps**2-der**2)) < .03
    print("PASS changing base point is nonlinear; small covariance transforms only to first order")
    q2=q(1,100)
    delta=(q(3,5),q(0),q(4,5))
    # Offset body/world origins in a planar slice induce a coordinate shear.
    cov2=((q(0),q(0)),(q(0),q2))
    a2=((1,-2),(0,1))
    new=mul(mul(a2,cov2),tr(a2))
    assert new==((q(1,25),q(-1,50)),(q(-1,50),q(1,100)))
    assert all(s>=0 for s in (new[0][0],new[1][1]))
    print("PASS pure angular uncertainty creates linear variance and correlation after shifting origin")
    def unit(v):
        return tuple(z/hypot(*v) for z in v)
    eps=.01
    nonlinear=[unit(tuple(a+eps*c for a,c in zip(delta,mv(b,s)))) for s in samples]
    mean,mat=covariance(nonlinear)
    assert hypot(*mean)<1
    normal=mv(mat,delta)
    assert hypot(*normal)>1e-8
    linear=mul(mul(b,cov),tr(b))
    assert mv(linear,delta)==(0,0,0)
    print("PASS finite ambient cloud mean leaves the sphere and need not share tangent rank")


if __name__=="__main__":
    main()

