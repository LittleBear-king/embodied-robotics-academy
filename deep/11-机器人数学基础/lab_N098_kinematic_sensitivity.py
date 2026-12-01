from math import atan2, cos, hypot, isclose, pi, sin, sqrt


L1,L2=2.,1.


def add(a,b):
    return tuple(x+y for x,y in zip(a,b))


def scale(a,s):
    return tuple(s*x for x in a)


def norm(a):
    return hypot(*a)


def mv(m,a):
    return tuple(sum(x*y for x,y in zip(row,a)) for row in m)


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def mul(a,b):
    return tuple(tuple(dot(row,col) for col in zip(*b)) for row in a)


def tip(q):
    a,b=q
    return L1*cos(a)+L2*cos(a+b),L1*sin(a)+L2*sin(a+b)


def jac(q):
    a,b=q
    return ((-L1*sin(a)-L2*sin(a+b),-L2*sin(a+b)),
            (L1*cos(a)+L2*cos(a+b),L2*cos(a+b)))


def difference(f,p,d,h=1e-5):
    return scale(add(f(add(p,scale(d,h))),scale(f(add(p,scale(d,-h))),-1)),1/(2*h))


def inverse(y,sign):
    x,z=y
    c=(x*x+z*z-L1*L1-L2*L2)/(2*L1*L2)
    if abs(c)>1:
        raise ValueError("outside reachable annulus")
    b=atan2(sign*sqrt(max(0,1-c*c)),c)
    return atan2(z,x)-atan2(L2*sin(b),L1+L2*cos(b)),b


def det(a):
    return a[0][0]*a[1][1]-a[0][1]*a[1][0]


def main():
    p=(0,pi/2)
    j=jac(p)
    assert norm(add(tip(p),(-2,-1)))<1e-14 and abs(det(j)-2)<1e-14
    d=(.4,-.3)
    assert norm(add(difference(tip,p,d),scale(mv(j,d),-1)))<1e-8
    print("PASS independent FK geometry, analytic Jacobian and directional difference")
    a,b=inverse((2,1),1),inverse((2,1),-1)
    assert a[1]>0>b[1] and norm(add(tip(a),scale(tip(b),-1)))<1e-14
    assert det(jac(a))>0>det(jac(b))
    try:
        inverse((4,0),1)
    except ValueError:
        pass
    else:
        raise AssertionError("unreachable target accepted")
    print("PASS both IK branches and unreachable point are distinct from singularity")
    straight=jac((0,0))
    d=(1,-3)
    assert mv(straight,d)==(0,0)
    assert tip(scale(d,.01))[0]<3
    near=jac((0,.001))
    assert 0<det(near)<.003 and abs(near[1][1]/det(near))>400
    print("PASS exact singular direction may change tip at higher order; nearby inversion amplifies")
    curved=lambda a:tip((a[0],-a[0]))
    a=.4
    d=mv(jac((a,-a)),(1,-1))
    assert norm(add(difference(curved,(a,),(1,)),scale(d,-1)))<1e-8
    assert norm(add(d,scale(mv(jac((a,-a)),(1,0)),-1)))>.9
    print("PASS closed-constraint parameterization uses a tangent lift, not an independent joint")
    exact_j=((-1,-1),(2,0))
    samples=[(a,2*b) for a in (-1,1) for b in (-1,1)]
    graph=[mv(exact_j,d) for d in samples]
    c=tuple(tuple(sum(v[i]*v[k] for v in graph)/4 for k in range(2)) for i in range(2))
    assert c==mul(mul(exact_j,((1,0),(0,4))),tuple(zip(*exact_j)))==((5,-2),(-2,4))
    print("PASS covariance from deterministic samples agrees with chain Jacobian")
    assert dot(exact_j[0],(1,-1))==0 and dot(exact_j[1],(1,-1))==2
    p0=(0,0)
    e=(2,-6)
    assert dot(jac(p0)[0],e)==0 and dot(jac(p0)[1],e)==0
    print("PASS sensor-projection blindness differs from the mechanical rank-loss witness")


if __name__=="__main__":
    main()

