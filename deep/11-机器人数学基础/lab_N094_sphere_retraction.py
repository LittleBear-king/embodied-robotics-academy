from fractions import Fraction as Q
from math import atan2, cos, hypot, isclose, sin, sqrt


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def add(a,b):
    return tuple(x+y for x,y in zip(a,b))


def scale(a,c):
    return tuple(c*x for x in a)


def diff(a,b):
    return hypot(*add(a,scale(b,-1)))


def normalized(a):
    size=hypot(*a)
    if size==0:
        raise ValueError("zero has no direction")
    return scale(a,1/size)


def retract(x,v):
    return normalized(add(x,v))


def exact(x,v):
    t=hypot(*v)
    if not t:
        return x
    return add(scale(x,cos(t)),scale(v,sin(t)/t))


def positive_chart(x,axis):
    if x[axis]<=0:
        raise ValueError("not in the positive hemisphere")
    return tuple(v for i,v in enumerate(x) if i!=axis)


def unchart(coords,axis):
    s=1-dot(coords,coords)
    if s<=0:
        raise ValueError("outside the chart's open unit disk")
    seq=iter(coords)
    return tuple(sqrt(s) if i==axis else next(seq) for i in range(3))


def main():
    x=tuple(Q(i,13) for i in (3,4,12))
    v=(4,-3,0)
    assert dot(x,x)==1 and dot(x,v)==0 and dot(v,v)==25
    assert dot(add(x,v),add(x,v))==26
    assert retract(x,(0,0,0))==tuple(float(t) for t in x)
    print("PASS exact sphere tangent and invalid Euclidean addition")
    z=positive_chart(x,2)
    e=positive_chart(x,0)
    assert diff(unchart(z,2),x)<1e-14 and diff(unchart(e,0),x)<1e-14
    assert diff(positive_chart(unchart(z,2),0),e)<1e-14
    for bad in ((1,0,0),(0,0,-1)):
        try:
            positive_chart(bad,2)
        except ValueError:
            continue
        raise AssertionError("boundary or wrong sign not rejected")
    print("PASS chart overlap and restricted chart domain")
    for u in (1e-2,1e-4,1e-5):
        p,m=retract(x,scale(v,u)),retract(x,scale(v,-u))
        fd=scale(add(p,scale(m,-1)),1/(2*u))
        assert abs(hypot(*p)-1)<1e-14
        assert diff(fd,v)<70*u*u+1e-10
    print("PASS retraction preserves unit domain and reproduces tangent derivative")
    for t in (.25,.125,.0625):
        r=retract(x,scale(v,t/5))
        g=exact(x,scale(v,t/5))
        assert isclose(dot(r,x),cos(atan2(t,1)),abs_tol=1e-14)
        assert isclose(dot(g,x),cos(t),abs_tol=1e-14)
        assert .30*t**3<diff(r,g)<.34*t**3
    print("PASS independent geodesic exposes finite-step difference despite same first order")
    neg=scale(x,-1)
    assert diff(exact(x,scale(v,3.141592653589793/5)),neg)<1e-14
    assert dot(retract(x,scale(v,10)),x)>0
    print("PASS normalization retraction cannot reach antipode, while the geodesic can")
    y=retract(x,scale(v,.05))
    assert abs(dot(y,v))>.1
    transported=add(v,scale(y,-dot(y,v)))
    assert abs(dot(y,transported))<1e-14 and diff(transported,v)>.1
    print("PASS tangent vector needs new-point representation, not blind reuse")


if __name__=="__main__":
    main()

