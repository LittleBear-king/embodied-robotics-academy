from fractions import Fraction as Q


def residual(x):
    return x*x-1


def jacobian(x):
    return 2*x


def cost(x):
    return residual(x)**2/2


def gauss_newton(x, damping=0):
    r,j=residual(x),jacobian(x)
    denom=j*j+damping
    if denom<=0:
        raise ValueError("singular or invalid normal equation")
    return -j*r/denom


def main():
    x=Q(1,10)
    r,j=residual(x),jacobian(x)
    eps=Q(1,100)
    assert (residual(x+eps)-residual(x-eps))/(2*eps)==j
    h=j*j+2*r
    assert h==Q(-97,50)
    assert (cost(x+eps)-2*cost(x)+cost(x-eps))/(eps*eps)==h+eps*eps
    print("PASS derivative, retained Gauss-Newton curvature and independent curvature remainder")
    gn=gauss_newton(x)
    assert gn==Q(99,20) and x+gn==Q(101,20)
    assert r+j*gn==0 and cost(x+gn)>cost(x)
    print("PASS undamped zero linear residual can strongly worsen the true residual")
    p=gauss_newton(x,Q(1))
    assert p==Q(99,520) and x+p==Q(151,520)
    assert cost(x+p)<cost(x)
    lin=r+j*p
    assert residual(x+p)==lin+p*p
    predicted=cost(x)-lin*lin/2
    actual=cost(x)-cost(x+p)
    assert actual>predicted>0
    print("PASS same residual and expansion point: damping improves with separately evaluated actual gain")
    newton=-j*r/h
    assert newton==Q(-99,970) and j*r*newton>0 and cost(x+newton)>cost(x)
    assert cost(x)==cost(-x) and residual(-1)==residual(1)==0
    print("PASS true Newton ascends at indefinite curvature; sign ambiguity remains")
    try:
        gauss_newton(Q(0))
    except ValueError:
        pass
    else:
        raise AssertionError("undamped singular point incorrectly accepted")
    assert gauss_newton(Q(0),1)==0 and cost(Q(1,8))<cost(Q(0))
    assert gauss_newton(Q(1),0)==0
    print("PASS damping makes zero-Jacobian system invertible but cannot create a direction")
    # Two differently named rows depend on x+y only.
    mat=((Q(1),Q(1)),(Q(2),Q(2)))
    v=(1,-1)
    assert tuple(sum(a*b for a,b in zip(row,v)) for row in mat)==(0,0)
    gram=((5,5),(5,5))
    assert gram[0][0]*gram[1][1]-gram[0][1]**2==0
    assert (gram[0][0]+1)*(gram[1][1]+1)-gram[0][1]**2==11
    print("PASS directional identifiability is distinct from regularized numerical invertibility")


if __name__=="__main__":
    main()

