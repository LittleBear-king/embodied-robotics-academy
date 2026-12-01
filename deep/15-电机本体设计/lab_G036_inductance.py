"""Synthetic reciprocal two-coordinate incremental inductance model."""
from math import sin, cos, cosh, tanh, log, pi, isclose

D0, Q0, LEAK = 2., 5., .5
THETA = .4
I = (1.3,-.7)


def mat(theta, leak=LEAK):
    if leak < 0:
        raise ValueError("invalid synthetic leakage")
    c,s=cos(theta),sin(theta)
    return ((D0*c*c+Q0*s*s+leak,(D0-Q0)*c*s),
            ((D0-Q0)*c*s,D0*s*s+Q0*c*c+leak))


def mv(m,v):
    return tuple(sum(a*b for a,b in zip(r,v)) for r in m)


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def by_rot_basis(theta,i,leak=LEAK):
    d=(cos(theta),sin(theta))
    q=(-sin(theta),cos(theta))
    return tuple(D0*dot(d,i)*u+Q0*dot(q,i)*v+leak*x
                 for u,v,x in zip(d,q,i))


def coenergy(theta,i):
    return dot(i,mv(mat(theta),i))/2


def angle_derivative(theta,i):
    c,s=cos(2*theta),sin(2*theta)
    k=D0-Q0
    return dot(i,mv(((-k*s,k*c),(k*c,k*s)),i))/2


def flux(x):
    # Completely independent synthetic scalar saturation analogue.
    return .6*x+1.4*tanh(x)


def increment(x):
    return .6+1.4/cosh(x)**2


def scalar_coenergy(x):
    return .3*x*x+1.4*log(cosh(x))


def posdef(m):
    (a,b),(c,d)=m
    return isclose(b,c,abs_tol=1e-12) and a>0 and a*d-b*c>0


def verify():
    assert not posdef(((1,2),(2,1)))
    assert dot((1,-1),mv(((1,2),(2,1)),(1,-1))) < 0
    h=1e-5
    for t in (0,THETA,-THETA,pi/2,pi):
        m=mat(t)
        assert posdef(m)
        assert all(isclose(a,b,abs_tol=1e-12) for a,b in zip(mv(m,I),by_rot_basis(t,I)))
        assert isclose(m[0][0]+m[1][1],D0+Q0+2*LEAK)
        assert isclose(m[0][0]*m[1][1]-m[0][1]**2,(D0+LEAK)*(Q0+LEAK))
        assert isclose((coenergy(t+h,I)-coenergy(t-h,I))/(2*h),
                       angle_derivative(t,I),abs_tol=1e-9)
        no=mat(t,0.)
        assert all(isclose(m[i][j]-no[i][j],LEAK if i==j else 0.,
                           abs_tol=1e-12) for i in range(2) for j in range(2))
    assert isclose(mat(THETA)[0][1],-mat(-THETA)[0][1])
    assert mat(THETA)[0][1]<0
    assert coenergy(THETA,I)>0
    assert isclose(angle_derivative(THETA,I),
                   angle_derivative(THETA,(-I[0],-I[1])))
    assert flux(2)/2 > increment(2) > .6
    for x in (-2,0,2):
        assert isclose((flux(x+h)-flux(x-h))/(2*h),increment(x),abs_tol=1e-9)
        assert isclose((scalar_coenergy(x+h)-scalar_coenergy(x-h))/(2*h),
                       flux(x),abs_tol=1e-9)


if __name__=="__main__":
    verify()
    print("PASS: determinant, independent basis, mutual sign, coenergy finite differences, slope vs secant")
    print("synthetic matrix",mat(THETA),"linkage",mv(mat(THETA),I))
    print("eigenvalues",D0+LEAK,Q0+LEAK,"coenergy",coenergy(THETA,I),
          "fixed-current angle derivative",angle_derivative(THETA,I))
    print("at I=2: secant / derivative",flux(2)/2,increment(2))
    print("TEACHING ONLY: no product inductance, torque, or release.")
