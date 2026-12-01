"""Manufactured annulus field: independent torque and energy checks, no hardware."""
from math import sin,cos,pi,tau,isclose

RI,RO,LENGTH,N,U,V=1.,2.,.2,2,1.3,.8
ALPHA=.31


def coefficients(inner,outer):
    u,v=RI**N,RO**N
    den=u/v-v/u
    return (inner/v-outer/u)/den,(u*outer-v*inner)/den


def ax(alpha):
    return coefficients(U*cos(N*alpha),V),coefficients(U*sin(N*alpha),0.)


def radial(r,co):
    a,b=co
    return a*r**N+b*r**(-N),N*(a*r**(N-1)-b*r**(-N-1))


def field(r,t,params):
    c,cr=radial(r,params[0])
    s,sr=radial(r,params[1])
    u,v=cos(N*t),sin(N*t)
    return N*(-c*v+s*u)/r, -(cr*u+sr*v)


def stress(alpha,r,n=192):
    p=ax(alpha)
    total=sum(a*b for a,b in (field(r,tau*(j+.5)/n,p) for j in range(n)))
    return tau*r*r*LENGTH*total/n


def dirichlet_energy(alpha):
    p=ax(alpha)
    # Green boundary integral, outward from annulus at both circles.
    return pi*LENGTH/2*sum(
        ro*value*der for radius,ro in ((RI,-RI),(RO,RO))
        for value,der in (radial(radius,p[0]),radial(radius,p[1])))


def volume_energy(alpha,n=4096):
    p=ax(alpha)
    dr=(RO-RI)/n
    total=0.
    for j in range(n):
        r=RI+(j+.5)*dr
        c,cr=radial(r,p[0])
        s,sr=radial(r,p[1])
        total+=r*(cr*cr+sr*sr+(N/r)**2*(c*c+s*s))
    return pi*LENGTH/2*dr*total


def virtual(alpha,dh=1e-5):
    return -(dirichlet_energy(alpha+dh)-dirichlet_energy(alpha-dh))/(2*dh)


def verify():
    ref=stress(ALPHA,1.4)
    assert ref<0
    for a in (0.,ALPHA,-ALPHA,.47):
        c,s=ax(a)
        assert isclose(radial(RI,c)[0],U*cos(N*a),abs_tol=1e-14)
        assert isclose(radial(RI,s)[0],U*sin(N*a),abs_tol=1e-14)
        assert isclose(radial(RO,c)[0],V,abs_tol=1e-14)
        assert isclose(radial(RO,s)[0],0.,abs_tol=1e-14)
        for r in (1.01,1.4,1.9):
            assert isclose(stress(a,r),virtual(a),abs_tol=1e-9)
        assert isclose(dirichlet_energy(a),volume_energy(a),abs_tol=1e-7)
        assert isclose(dirichlet_energy(a),dirichlet_energy(-a),abs_tol=1e-14)
    assert isclose(ref,-stress(-ALPHA,1.4),abs_tol=1e-14)
    assert abs(ref-(-virtual(ALPHA)))>.1  # deliberately wrong virtual-work sign
    c,s=ax(ALPHA)
    for r in (1.2,1.7):
        # Independent anti-symmetric coefficient cross-term from angular integral.
        exact=2*pi*LENGTH*N*N*(s[0]*c[1]-c[0]*s[1])
        assert isclose(stress(ALPHA,r),exact,abs_tol=1e-12)
    return ref


if __name__=="__main__":
    result=verify()
    print("PASS: contour stress, Green/volume energy, virtual derivative, sign and radius witnesses")
    print("stress 3 contours",tuple(round(stress(ALPHA,r),9) for r in (1.01,1.4,1.9)))
    print("virtual signed",round(virtual(ALPHA),9),"wrong sign",round(-virtual(ALPHA),9))
    print("boundary/volume energy",round(dirichlet_energy(ALPHA),9),round(volume_energy(ALPHA),9))
    print("TEACHING ONLY: source-free normalized annulus; no real torque, material, device or approval.")
