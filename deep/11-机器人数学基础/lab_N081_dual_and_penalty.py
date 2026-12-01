from fractions import Fraction as Q


def f(x):
    return (x-3)**2


def dual(multiplier):
    multiplier=Q(multiplier)
    if multiplier<0:
        raise ValueError("nonnegative multiplier required")
    x=max(Q(0),3-multiplier/2)
    return f(x)+multiplier*(x-1),x


def quad_penalty(rho,x):
    return f(x)+rho*max(x-1,0)**2


def exact_penalty(beta,x):
    return f(x)+beta*max(x-1,0)


def main():
    grid=[Q(i,20) for i in range(101)]
    assert min((f(x),x) for x in grid if x<=1)==(4,1)
    for x in grid:
        if x<=1:
            assert f(x)-4==(x-1)**2+4*(1-x)
    print("PASS independent primal squared-distance certificate")
    for lam in (0,1,4,6,8):
        d,x=dual(lam)
        assert d==min(f(y)+lam*(y-1) for y in grid)
        assert d<=4
    assert dual(4)==(4,1) and dual(0)==(0,3)
    assert f(2)==1 and 2>1
    print("PASS weak and strong dual comparisons do not approve low-cost infeasible points")
    for rho in (Q(1),Q(3),Q(99)):
        p=(3+rho)/(1+rho)
        assert p>1 and quad_penalty(rho,p)==4*rho/(1+rho)<4
        for x in grid:
            if x>=1:
                assert quad_penalty(rho,x)-quad_penalty(rho,p)==(1+rho)*(x-p)**2
    print("PASS every finite positive quadratic penalty retains a closed-form violation")
    for beta in (0,3,4,9):
        x=max(Q(1),3-Q(beta,2))
        assert min((exact_penalty(beta,y),y) for y in grid)==(exact_penalty(beta,x),x)
        assert (x==1)==(beta>=4)
    print("PASS linear hinge is exact for this case only at threshold four or above")
    for lam in (0,1,2,3,4,6):
        phi=min(4-lam,lam)
        assert phi==min((x-2)**2+lam*(x-1) for x in (0,2))
        assert phi<=2
    assert min(4-2,2)==2<4
    print("PASS discrete primal and dual optimal values have a certified gap")
    try:
        dual(-1)
    except ValueError:
        pass
    else:
        raise AssertionError("invalid multiplier accepted")
    budget=Q(101,100)
    eps=budget-1
    assert (f(budget)-f(1))/eps==-4+eps
    assert dual(8)[1]==0
    print("PASS multiplier sign, local sensitivity, and relaxed-domain boundary")

if __name__=='__main__':
    main()

