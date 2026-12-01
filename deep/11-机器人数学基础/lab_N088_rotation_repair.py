from math import cos, hypot, isclose, pi, sin, sqrt
from itertools import product


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])


def norm(a):
    return hypot(*a)


def T(m):
    return tuple(zip(*m))


def vec(m,v):
    return tuple(dot(row,v) for row in m)


def mul(a,b):
    return T(tuple(vec(a,c) for c in T(b)))


def det(m):
    a,b,c=T(m)
    return dot(a,cross(b,c))


def normalized(a):
    n=norm(a)
    if n<1e-12:
        raise ValueError("degenerate axis")
    return tuple(v/n for v in a)


def repair(m):
    a,b,c=T(m)
    if det(m)<=0:
        raise ValueError("reflection or degenerate input requires separate diagnosis")
    u=normalized(a)
    v=normalized(tuple(z-dot(u,b)*x for z,x in zip(b,u)))
    return T((u,v,cross(u,v)))


def rotation(axis,theta):
    a=normalized(axis)
    basis=((1,0,0),(0,1,0),(0,0,1))
    c,s=cos(theta),sin(theta)
    return T(tuple(tuple(c*e_i+s*x_i+(1-c)*dot(a,e)*a_i
                         for e_i,x_i,a_i in zip(e,cross(a,e),a))
                   for e in basis))


def frob(a,b):
    return sqrt(sum((x-y)**2 for ra,rb in zip(a,b) for x,y in zip(ra,rb)))


def main():
    i=((1,0,0),(0,1,0),(0,0,1))
    x,y,z=i
    r=rotation(z,pi/2)
    assert frob(r,((0,-1,0),(1,0,0),(0,0,1)))<1e-12
    assert frob(mul(T(r),r),i)<1e-12 and isclose(det(r),1)
    print("PASS Rodrigues with independent ninety-degree axis witnesses")
    m=((.015,-.995,.01),(1.01,.019,-.01),(.01,.008,1.004))
    q=repair(m)
    assert frob(mul(T(m),m),i)>1e-3
    assert frob(mul(T(q),q),i)<1e-12 and isclose(det(q),1)
    assert frob(q,r)<.04
    v=(2.,-3.,4.)
    assert isclose(norm(vec(q,v)),norm(v))
    print("PASS small positive-handed drift repairs measure and matches known nominal")
    reflection=((-1,0,0),(0,1,0),(0,0,1))
    assert mul(T(reflection),reflection)==i and det(reflection)==-1
    for bad in (reflection,((1,2,0),(0,0,0),(0,0,1))):
        try:
            repair(bad)
        except ValueError:
            continue
        raise AssertionError("invalid input silently repaired")
    print("PASS reflection and degenerate direction rejected separately from ordinary drift")
    eps=1e-6
    y1=vec(rotation(x,eps),v)
    approx=tuple((a-b)/eps for a,b in zip(y1,v))
    assert norm(tuple(a-b for a,b in zip(approx,cross(x,v))))<4e-6
    assert frob(rotation(x,pi),rotation(tuple(-a for a in x),pi))<1e-12
    print("PASS local derivative and half-turn sign ambiguity")
    assert frob(mul(r,rotation(x,.1)),mul(rotation(vec(r,x),.1),r))<1e-12
    assert frob(mul(r,rotation(x,.1)),mul(rotation(x,.1),r))>.1
    print("PASS equivalent body/world perturbations have rotated axes, not identically numbered axes")
    def euler(yaw,pitch,roll):
        return mul(mul(rotation(z,yaw),rotation(y,pitch)),rotation(x,roll))
    assert frob(euler(.3,pi/2,.1),euler(.7,pi/2,.5))<1e-12
    assert frob(euler(.3,0,.1),euler(.7,0,.5))>.1
    print("PASS singular Euler chart: distinct parameters give the same rotation only at the tested singular posture")


if __name__=="__main__":
    main()

