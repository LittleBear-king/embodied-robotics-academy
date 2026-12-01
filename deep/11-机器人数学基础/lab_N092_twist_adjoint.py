from math import cos, hypot, pi, sin, sqrt


def ident(n):
    return tuple(tuple(int(i==j) for j in range(n)) for i in range(n))


def mul(a,b):
    return tuple(tuple(sum(x*y for x,y in zip(r,c)) for c in zip(*b)) for r in a)


def apply(a,v):
    return tuple(sum(x*y for x,y in zip(r,v)) for r in a)


def combine(a,b):
    return tuple(x+y for x,y in zip(a,b))


def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])


def scale(m,c):
    return tuple(tuple(c*x for x in r) for r in m)


def add(a,b):
    return tuple(combine(r,s) for r,s in zip(a,b))


def gap(a,b):
    return sqrt(sum((x-y)**2 for r,s in zip(a,b) for x,y in zip(r,s)))


def hat(w):
    x,y,z=w
    return ((0,-z,y),(z,0,-x),(-y,x,0))


def block(r,t,bottom):
    return tuple((*row,x) for row,x in zip(r,t))+(bottom,)


def inverse(t):
    r=tuple(row[:3] for row in t[:3])
    rt=tuple(zip(*r))
    p=tuple(row[3] for row in t[:3])
    return block(rt,tuple(-x for x in apply(rt,p)),(0,0,0,1))


def xi(v,w):
    return block(hat(w),v,(0,0,0,0))


def ad(t,v,w):
    r=tuple(row[:3] for row in t[:3])
    p=tuple(row[3] for row in t[:3])
    rw=apply(r,w)
    return combine(apply(r,v),cross(p,rw)),rw


def power(a):
    result=term=ident(len(a))
    for n in range(1,45):
        term=scale(mul(term,a),1/n)
        result=add(result,term)
    return result


def closed(v,w):
    theta=hypot(*w)
    k=hat(w)
    k2=mul(k,k)
    if theta<1e-5:
        t2=theta*theta
        a=1-t2/6+t2*t2/120
        b=.5-t2/24+t2*t2/720
        c=1/6-t2/120+t2*t2/5040
    else:
        a=sin(theta)/theta
        b=2*sin(theta/2)**2/(theta*theta)
        c=(theta-sin(theta))/theta**3
    r=add(add(ident(3),scale(k,a)),scale(k2,b))
    j=add(add(ident(3),scale(k,b)),scale(k2,c))
    return block(r,apply(j,v),(0,0,0,1))


def main():
    r=((0,-1,0),(1,0,0),(0,0,1))
    p=(3,-2,5)
    t=block(r,p,(0,0,0,1))
    v,w=(2,-1,3),(1,0,2)
    vw,ww=ad(t,v,w)
    assert (vw,ww)==((-8,-4,6),(0,1,2))
    assert xi(vw,ww)==mul(mul(t,xi(v,w)),inverse(t))
    print("PASS independent block conjugation matches exact six-coordinate adjoint")
    x=(1,-3,2)
    world=combine(apply(r,x),p)
    local_vel=combine(v,cross(w,x))
    world_vel=combine(vw,cross(ww,world))
    assert world==(6,-1,7) and apply(r,local_vel)==world_vel==(1,8,0)
    print("PASS same physical point velocity agrees in both coordinate systems")
    local_v,local_w=ad(t,(0,0,0),(0,0,1))
    assert local_v==(-2,-3,0) and local_w==(0,0,1)
    assert combine(local_v,cross(local_w,p))==(0,0,0)
    assert ad(t,(1,0,0),(0,0,0))==((0,1,0),(0,0,0))
    print("PASS origin shift couples pure rotation but not pure translation")
    h=.001
    a=power(scale(xi(v,w),h))
    b=power(scale(xi(vw,ww),h))
    assert gap(mul(mul(t,a),inverse(t)),b)<1e-13
    assert gap(mul(b,t),mul(t,a))<1e-13
    print("PASS exponential conjugacy gives equivalent left and right updates")
    k=block(((1,0,0),(0,0,-1),(0,1,0)),(2,1,-1),(0,0,0,1))
    assert ad(mul(t,k),v,w)==ad(t,*ad(k,v,w))
    print("PASS adjoint preserves frame composition in the specified order")
    v2,w2=(pi,-pi/2,0),(0,0,pi/2)
    e=closed(v2,w2)
    assert gap(e,power(xi(v2,w2)))<1e-13
    assert abs(e[0][3]-3)<1e-13 and abs(e[1][3]-1)<1e-13
    assert closed(v,(0,0,0))==block(ident(3),v,(0,0,0,1))
    print("PASS SE(3) exponential translation is coupled, with pure translation limit")


if __name__=="__main__":
    main()

