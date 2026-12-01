from math import cos, isclose, pi, sin, sqrt


def ident(n):
    return tuple(tuple(int(i==j) for j in range(n)) for i in range(n))


def scale(a,c):
    return tuple(tuple(c*x for x in row) for row in a)


def add(a,b):
    return tuple(tuple(x+y for x,y in zip(ra,rb)) for ra,rb in zip(a,b))


def sub(a,b):
    return add(a,scale(b,-1))


def tr(a):
    return tuple(zip(*a))


def mul(a,b):
    return tuple(tuple(sum(x*y for x,y in zip(row,col)) for col in tr(b)) for row in a)


def norm(a):
    return sqrt(sum(x*x for row in a for x in row))


def sums(a,k=40):
    result=term=ident(len(a))
    for i in range(1,k+1):
        term=scale(mul(term,a),1/i)
        result=add(result,term)
    return result


def rot(t):
    return ((cos(t),-sin(t)),(sin(t),cos(t)))


def main():
    j=((0,-1),(1,0))
    assert mul(j,j)==scale(ident(2),-1)
    assert norm(sub(sums(scale(j,pi/3)),rot(pi/3)))<1e-13
    assert norm(sub(sums(scale(j,-pi/4)),rot(-pi/4)))<1e-13
    print("PASS independent power series matches the sine-cosine exponential")
    a,b=.3,-.7
    assert norm(sub(mul(rot(a),rot(b)),rot(a+b)))<1e-14
    assert norm(sub(mul(tr(rot(a)),rot(a)),ident(2)))<1e-14
    assert norm(sub(rot(a+2*pi),rot(a)))<1e-14
    print("PASS planar composition and period are distinct from global coordinate uniqueness")
    h=1e-4
    finite=scale(sub(rot(h),rot(-h)),1/(2*h))
    assert norm(sub(finite,j))<3e-9
    fake=add(ident(2),scale(j,h))
    assert norm(sub(mul(tr(fake),fake),scale(ident(2),1+h*h)))<1e-16
    assert norm(sub(mul(tr(fake),fake),ident(2)))>1e-9
    print("PASS generator gives correct local derivative but first-order matrix update is not a rotation")
    jx=((0,0,0),(0,0,-1),(0,1,0))
    jy=((0,0,1),(0,0,0),(-1,0,0))
    jz=((0,-1,0),(1,0,0),(0,0,0))
    assert sub(mul(jx,jy),mul(jy,jx))==jz
    h=.001
    forward=sums(scale(jx,h))
    left=sums(scale(jy,h))
    comm=mul(mul(forward,left),mul(tr(forward),tr(left)))
    assert norm(sub(scale(sub(comm,ident(3)),1/(h*h)),jz))<.002
    print("PASS noncommuting rotation generators produce a second-order cross-axis term")
    xi=((0,-1,2),(1,0,-1),(0,0,0))
    transform=sums(scale(xi,pi/2))
    named=((0,-1,3),(1,0,1),(0,0,1))
    assert norm(sub(transform,named))<1e-13
    assert not isclose(transform[0][2],pi)
    print("PASS translating with a rotating body frame requires integrating rotated velocity")
    base=rot(.4)
    left_t=mul(rot(h),base)
    right_t=mul(base,rot(h))
    assert norm(sub(left_t,right_t))<1e-14
    approx=scale(sub(right_t,base),1/h)
    assert norm(sub(approx,mul(base,j)))<.001
    print("PASS tangent transported to a pose using independent right finite difference")


if __name__=="__main__":
    main()

