from math import acos, cos, degrees, hypot, isclose, pi, radians, sin


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def neg(a):
    return tuple(-x for x in a)


def normalized(a):
    n=hypot(*a)
    if n<1e-12:
        raise ValueError("invalid zero quaternion")
    return tuple(x/n for x in a)


def axis_q(axis,deg):
    a=normalized(axis)
    t=radians(deg)/2
    return (cos(t),*(sin(t)*x for x in a))


def product(a,b):
    w,x,y,z=a
    p,i,j,k=b
    return (w*p-x*i-y*j-z*k,w*i+x*p+y*k-z*j,
            w*j-x*k+y*p+z*i,w*k+x*j-y*i+z*p)


def rotate(q,v):
    w,*u=q
    return product(product(q,(0,*v)),(w,*neg(u)))[1:]


def value(a,b,t,short=True):
    a,b=normalized(a),normalized(b)
    d=dot(a,b)
    if short and d<0:
        b,d=neg(b),-d
    d=min(1.,max(-1.,d))
    if d>1-1e-10:
        return normalized(tuple((1-t)*x+t*y for x,y in zip(a,b)))
    if d<-1+1e-10:
        raise ValueError("antipodal inputs have no unique unadjusted interpolation axis")
    th=acos(d)
    return tuple((sin((1-t)*th)*x+sin(t*th)*y)/sin(th) for x,y in zip(a,b))


def close(a,b):
    return all(isclose(x,y,abs_tol=1e-10) for x,y in zip(a,b))


def angle(a,b):
    return degrees(2*acos(min(1.,abs(dot(normalized(a),normalized(b))))))


def main():
    x,y,z=(1,0,0),(0,1,0),(0,0,1)
    a,b=axis_q(z,170),axis_q(z,-170)
    assert close(rotate(a,x),rotate(neg(a),x))
    assert close(rotate(axis_q(z,90),x),y)
    print("PASS double cover with independent right-hand geometric action")
    short=value(a,b,.5)
    long=value(a,b,.5,False)
    assert close(rotate(short,x),(-1,0,0))
    assert close(rotate(long,x),x)
    print("PASS 170 to -170 example: short midpoint is a half-turn, wrong midpoint is identity")
    for route,need in ((True,20),(False,340)):
        samples=[value(a,b,k/8,route) for k in range(9)]
        assert all(isclose(hypot(*q),1,abs_tol=1e-12) for q in samples)
        steps=[angle(s,t) for s,t in zip(samples,samples[1:])]
        assert all(isclose(step,need/8,abs_tol=1e-9) for step in steps)
        assert close(rotate(samples[0],x),rotate(a,x))
        assert close(rotate(samples[-1],x),rotate(b,x))
    print("PASS equal endpoint orientation and unit norms do not prevent a 340-degree wrong path")
    for r in (0,.25,.5,.75,1):
        assert close(rotate(value(a,b,r),y),rotate(value(a,neg(b),r),y))
        assert close(rotate(value(neg(a),b,r),y),rotate(value(a,b,r),y))
    print("PASS shortest-path sign correction is invariant to either stored representative")
    assert close(value(a,neg(a),.5),a)
    try:
        value(a,neg(a),.5,False)
    except ValueError:
        pass
    else:
        raise AssertionError("unresolved antipodal axis")
    almost=axis_q(z,170+1e-5)
    assert isclose(hypot(*value(a,almost,.5)),1,abs_tol=1e-12)
    print("PASS antipodal ambiguity and near-coincident normalized fallback are distinct")
    r,s=axis_q(z,90),axis_q(x,90)
    assert close(rotate(product(r,s),y),rotate(r,rotate(s,y)))
    assert not close(rotate(product(r,s),y),rotate(product(s,r),y))
    print("PASS Hamilton active composition order with independent staged action")


if __name__=="__main__":
    main()

