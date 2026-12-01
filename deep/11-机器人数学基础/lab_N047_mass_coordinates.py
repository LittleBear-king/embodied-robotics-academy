"""Deterministic exact offline integration of one synthetic plate."""
from fractions import Fraction as F
from math import factorial

def simpson_unit(fn,n):
    assert n>0 and n%2==0
    return sum((1 if i in (0,n) else 4 if i%2 else 2)*fn(F(i,n))
               for i in range(n+1))/F(3*n)

def rho(x,y):
    return 1+x+2*y

def duffy_mass(n, density=rho, jac=lambda s:2*(1-s)):
    return simpson_unit(lambda s:simpson_unit(
        lambda t:density(2*(1-s)*t,s)*jac(s),n),n)

def simplex_monomial(i,j):
    return F(factorial(i)*factorial(j),factorial(i+j+2))

def integrate_tri(coeffs):
    return sum(c*simplex_monomial(i,j) for (i,j),c in coeffs.items())

def run():
    # Cartesian first integrate y from 0 to 1-x/2:
    # result 2-x/2-x^2/4 and antiderivative at x=2.
    direct=2*2-F(2)**2/4-F(2)**3/12
    assert direct==F(7,3)
    via_affine=integrate_tri({(0,0):2,(1,0):4,(0,1):4})
    assert via_affine==direct
    print("PASS independent Cartesian primitive and swapped affine triangle")
    for n in [2,4,8]:
        assert duffy_mass(n)==direct
        assert duffy_mass(n,lambda x,y:1)==1
    print("PASS collapsed-edge map with variable determinant and exact quadrature")
    assert duffy_mass(4,jac=lambda s:1)==F(5,2)
    assert duffy_mass(4,jac=lambda s:-2*(1-s))==-direct
    assert duffy_mass(4,lambda x,y:1,jac=lambda s:1)==1
    print("PASS omitted weight is masked by constant density; signed weight invalid")
    mx=duffy_mass(4,lambda x,y:x*rho(x,y))
    my=duffy_mass(4,lambda x,y:y*rho(x,y))
    assert (mx,my)==(F(5,3),F(5,6))
    assert (mx/direct,my/direct)==(F(5,7),F(5,14))
    print("PASS first moments and centroid with distinct units")
    # Exact mapped sample in the positive-area interior and full edge collapse.
    s,t=F(1,4),F(1,3)
    x,y=2*(1-s)*t,s
    assert (x,y)==(F(1,2),F(1,4))
    assert (y,x/(2*(1-y)))==(s,t)
    assert all((2*(1-F(1))*k,F(1))==(0,1) for k in [0,F(1,3),1])
    print("PASS interior inverse and zero-area boundary degeneracy")
    # Affine map over full unit square: exact polynomial integral, but wrong domain.
    affine_square_mass=simpson_unit(lambda u:simpson_unit(
        lambda v: 2*rho(2*v,u),4),4)
    assert affine_square_mass==6 and affine_square_mass!=direct
    print("PASS quadrature exactness cannot rescue a wrong domain")
if __name__=="__main__":
    run()

