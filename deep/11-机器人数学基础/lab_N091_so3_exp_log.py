from math import atan2, cos, hypot, pi, sin, sqrt


I=((1.,0.,0.),(0.,1.,0.),(0.,0.,1.))


def hat(v):
    x,y,z=v
    return ((0.,-z,y),(z,0.,-x),(-y,x,0.))


def scale(m,c):
    return tuple(tuple(c*x for x in r) for r in m)


def add(a,b):
    return tuple(tuple(x+y for x,y in zip(r,s)) for r,s in zip(a,b))


def mul(a,b):
    return tuple(tuple(sum(x*y for x,y in zip(r,s)) for s in zip(*b)) for r in a)


def gap(a,b):
    return sqrt(sum((x-y)**2 for r,s in zip(a,b) for x,y in zip(r,s)))


def exp(v):
    t=hypot(*v)
    k=hat(v)
    if t<1e-5:
        p=1-t*t/6+t**4/120
        q=.5-t*t/24+t**4/720
    else:
        p=sin(t)/t
        q=2*sin(t/2)**2/(t*t)
    return add(add(I,scale(k,p)),scale(mul(k,k),q))


def power(v):
    omega=hat(v)
    s=term=I
    for k in range(1,45):
        term=scale(mul(term,omega),1/k)
        s=add(s,term)
    return s


def log(r):
    c=min(1.,max(-1.,(sum(r[k][k] for k in range(3))-1)/2))
    v=tuple(.5*(r[i][j]-r[j][i]) for i,j in ((2,1),(0,2),(1,0)))
    s=hypot(*v)
    t=atan2(s,c)
    if t<1e-7:
        return v
    if pi-t<1e-4:
        m=tuple(tuple((r[i][j]+r[j][i])/2-(c if i==j else 0)
                      for j in range(3)) for i in range(3))
        p=max(range(3),key=lambda j:m[j][j])
        a=tuple(m[i][p] for i in range(3))
        n=hypot(*a)
        if s>1e-12 and sum(x*y for x,y in zip(a,v))<0:
            n=-n
        return tuple(t*x/n for x in a)
    return tuple(t*x/s for x in v)


def main():
    u=tuple(x/sqrt(14) for x in (1.,-2.,3.))
    v=tuple(1.2*x for x in u)
    assert gap(exp(v),power(v))<1e-13
    assert hypot(*(a-b for a,b in zip(log(exp(v)),v)))<1e-13
    print("PASS analytic inverse and independent power series for regular angles")
    tiny=(1e-10,-2e-10,3e-10)
    assert exp((0,0,0))==I and log(I)==(0,0,0)
    assert hypot(*(a-b for a,b in zip(log(exp(tiny)),tiny)))<1e-18
    assert 1-cos(1e-10)==0 and sin(1e-10/2)>0
    print("PASS small-angle branch avoids the subtractive cancellation witness")
    half=tuple(pi*x for x in u)
    f=exp(half)
    assert gap(f,exp(tuple(-x for x in half)))<1e-14
    assert gap(exp(log(f)),f)<1e-13
    assert hypot(*log(f))>3.14
    print("PASS half-turn reconstructs without a unique axis sign")
    for eps in (-1e-7,1e-7):
        m=exp(tuple((pi+eps)*x for x in u))
        h=log(m)
        assert gap(exp(h),m)<1e-10
        assert sum(x*y for x,y in zip(h,u))*eps<0
    print("PASS near-pi principal branch changes sign while rotations remain continuous")
    x=(.01,0,0)
    y=(0,.01,0)
    forward=mul(exp(x),exp(y))
    reverse=mul(exp(y),exp(x))
    assert gap(forward,reverse)>1e-4
    assert gap(forward,exp((.01,.01,0)))>1e-5
    print("PASS exponentiating a sum is not exact composition for different axes")
    left=exp(tuple((pi-.001)*x for x in u))
    right=exp(tuple((pi+.001)*x for x in u))
    rel=mul(tuple(zip(*left)),right)
    assert abs(hypot(*log(rel))-.002)<1e-12
    assert hypot(*(a-b for a,b in zip(log(left),log(right))))>6
    print("PASS logarithm coordinate subtraction can see a false jump in a small relative angle")


if __name__=="__main__":
    main()

