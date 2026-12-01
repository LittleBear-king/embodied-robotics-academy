"""Manufactured polar field and sector parity; no physical geometry or solver."""
from math import cos,sin,tau,isclose

N=6
W=tau/N
RAD=.8
LENGTH=.2
HARMONICS=((3,1.,1.),)  # (integer order, cosine r^2 coefficient, sine r^3 coefficient)
PERIODIC=((6,1.,1.),)
BROKEN=HARMONICS+((1,.3,-.2),)


def field(r,theta,terms):
    potential=dt=dr=0.
    for n,a,b in terms:
        x=n*theta
        c,s=cos(x),sin(x)
        potential+=a*r*r*c+b*r**3*s
        dt+=n*(-a*r*r*s+b*r**3*c)
        dr+=2*a*r*c+3*b*r*r*s
    return potential,dt/r,-dr   # polar B_r, B_theta in local rotated basis


def seam(r,terms,sign):
    a,br,_=field(r,0,terms)
    b,cr,_=field(r,W,terms)
    qminus=-br                 # left ray outward normal = -e_theta
    qplus=cr                   # right ray outward normal = +e_theta
    return b-sign*a,qplus+sign*qminus


def moment(terms,start,width,count):
    products=[]
    for k in range(count):
        _,br,bt=field(RAD,start+width*(k+.5)/count,terms)
        products.append(br*bt)
    return RAD**2*LENGTH*width*sum(products)/count


def exact_full(terms):
    # Finite set of distinct integer harmonics, full-turn orthogonality.
    mean=sum(n*a*b*RAD**3/2 for n,a,b in terms)
    return RAD**2*LENGTH*tau*mean


def verify():
    close=lambda a,b:isclose(a,b,abs_tol=1e-12,rel_tol=1e-12)
    assert all(close(x,0) for x in seam(RAD,HARMONICS,-1))
    assert all(close(x,0) for x in seam(RAD,PERIODIC,1))
    assert not all(close(x,0) for x in seam(RAD,PERIODIC,-1))
    assert not all(close(x,0) for x in seam(RAD,HARMONICS,1))
    assert not all(close(x,0) for x in seam(RAD,BROKEN,-1))
    for j in range(7):
        r=.2+.1*j
        for t in (.11,.2,.7):
            a=field(r,t,HARMONICS)
            b=field(r,t+W,HARMONICS)
            assert all(close(u,-v) for u,v in zip(a,b))
            c=field(r,t+N*W,HARMONICS)
            assert all(close(u,v) for u,v in zip(a,c))
    for n in (96,192,384):
        a=moment(HARMONICS,0,W,n)
        b=moment(HARMONICS,0,tau,N*n)
        assert close(a*N,b) and close(b,exact_full(HARMONICS))
        assert close(N*moment(HARMONICS,.137,W,n),b)
        assert close(N*moment(PERIODIC,0,W,n),exact_full(PERIODIC))
        full=moment(BROKEN,0,tau,N*n)
        assert close(full,exact_full(BROKEN))
        assert abs(N*moment(BROKEN,0,W,n)-full)>.01
    # An odd number of anti-periodic patches leaves a sign mismatch on closure.
    assert (-1)**N==1 and (-1)**5!=1


if __name__=="__main__":
    verify()
    print("PASS: paired trace/conormal, rotated local field, six-sector torque, broken symmetry")
    for name,terms in (("valid anti",HARMONICS),("broken by order one",BROKEN)):
        print(name,"seam",tuple(round(x,8) for x in seam(RAD,terms,-1)),
              "scaled sector",round(N*moment(terms,0,W,384),8),
              "full",round(moment(terms,0,tau,2304),8))
    print("TEACHING ONLY: manufactured polar functions, no actual motor or design data.")
