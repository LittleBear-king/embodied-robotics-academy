from fractions import Fraction as Q


def f(x):
    a,b=x
    return a*a+a*b+b*b


def grad(x):
    a,b=x
    return (2*a+b,a+2*b)


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def step(x, alpha):
    return tuple(a-alpha*g for a,g in zip(x,grad(x)))


def armijo(x, alpha=Q(1), sigma=Q(1,4), budget=16, feasible=lambda p: True):
    initial = f(x)
    gradnorm = dot(grad(x), grad(x))
    tried = []
    if gradnorm==0:
        return (Q(0),x,())
    for _ in range(budget):
        y = step(x,alpha)
        passed = feasible(y) and f(y)<=initial-sigma*alpha*gradnorm
        tried.append((alpha,passed))
        if passed:
            return alpha,y,tuple(tried)
        alpha /= 2
    return None,None,tuple(tried)


def main():
    a, x0=Q(5,14),(Q(2),Q(0))
    exact=step(x0,a)
    assert exact==(Q(4,7),Q(-5,7))
    assert f(exact)==Q(3,7) and dot(grad(x0),grad(exact))==0
    # Independent expansion of restriction to ray; stationary a=20/(2*28).
    for s in (Q(0),Q(1,4),a,Q(1,2),Q(1)):
        assert f(step(x0,s))==4-20*s+28*s*s>=f(exact)
    print("PASS exact line minimizer and independent scalar polynomial")
    hi=(1,1)
    assert step(hi,Q(2,3))==(-1,-1)
    assert f(step(hi,Q(2,3)))==f(hi)
    b=hi
    for n in range(1,5):
        b=step(b,Q(3,4))
        assert b==((Q(-5,4))**n,)*2
        assert f(b)==3*Q(25,16)**n
    print("PASS high curvature mode oscillates and diverges for excess step")
    lo=(1,-1)
    assert step(lo,Q(3,4))==(Q(1,4),Q(-1,4))
    assert f(step(lo,Q(3,4)))==Q(1,16)
    descent=step(hi,Q(1,3))
    assert descent==(0,0)
    print("PASS same step is safe in weak direction and different steps change high mode")
    chosen,p,tried=armijo(x0)
    assert (chosen,p,tried)==(Q(1,2),(0,-1),((1,False),(Q(1,2),True)))
    assert f(p)==1 and chosen!=a
    print("PASS backtracking rejects first trial and certifies sufficient decrease, not exact minimization")
    restricted=lambda p:p[0]>=1
    chosen,p,tried=armijo(x0,feasible=restricted)
    assert (chosen,p,tried)==(Q(1,4),(1,Q(-1,2)),
                              ((1,False),(Q(1,2),False),(Q(1,4),True)))
    assert not restricted(exact) and f(p)==Q(3,4)
    print("PASS sufficient decrease alone does not preserve hard halfspace")
    assert armijo(x0,budget=1)==(None,None,((1,False),))
    assert armijo((0,0))==(0,(0,0),())
    assert armijo((1,Q(-1,2)),budget=4,feasible=restricted)[:2]==(None,None)
    print("PASS bounded failure, stationary case, and constrained no-step are distinguished")


if __name__=="__main__":
    main()

