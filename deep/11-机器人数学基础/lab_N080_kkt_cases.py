from fractions import Fraction as Q
from itertools import product


def cost(point,target):
    return sum((a-b)**2 for a,b in zip(point,target))


def verify(point,target,lam):
    x,y=point
    a,b=target
    l0,l1,l2=lam
    g=(-x,-y,x+y-2)
    station=(2*(x-a)-l0+l2,2*(y-b)-l1+l2)
    return (all(v<=0 for v in g),all(l>=0 for l in lam),
            all(l*v==0 for l,v in zip(lam,g)),station==(0,0))


def main():
    half=Q(1,2)
    examples=(
        ((half,half),(half,half),(0,0,0)),
        ((2,2),(1,1),(0,0,2)),
        ((-1,1),(0,1),(2,0,0)),
        ((3,-1),(2,0),(0,4,2)),
        ((0,1),(0,1),(0,0,0)),
    )
    grid={(Q(i,4),Q(j,4)) for i,j in product(range(9),repeat=2) if i+j<=8}
    for target,p,lam in examples:
        assert all(verify(p,target,lam))
        assert min((cost(q,target),q) for q in grid)==(cost(p,target),p)
    print("PASS five exact KKT regimes and independent finite-grid witnesses")
    target,p,lam=examples[1]
    for q in grid:
        mx,my=q
        # At (1,1), expansion makes cross term a nonnegative margin certificate.
        assert cost(q,target)-cost(p,target)==cost(q,p)+2*(2-mx-my)
    print("PASS independent continuous convex lower bound expansion")
    assert verify(p,target,(0,0,-2))==(True,False,True,False)
    assert verify((half,half),(half,half),(0,0,2))==(True,True,False,False)
    assert (not verify((3,0),(3,0),(0,0,0))[0])
    print("PASS wrong sign, inactive multiplier, and infeasible stationary point rejected")
    nu=Q(-1)
    assert 2*half+nu==0 and half+half-1==0
    for i in range(-8,9):
        t=Q(i,4)
        assert t*t+(1-t)**2==Q(1,2)+2*(t-half)**2
    print("PASS signed equality multiplier matches independent constrained square completion")
    eps=Q(1,100)
    value=lambda budget:2*(Q(budget)/2-2)**2
    assert (value(2+eps)-value(2))/eps==-2+eps/2
    assert verify((0,1),(0,1),(0,0,0))==(True,)*4
    print("PASS local shadow derivative and active constraint with zero multiplier")
    f=lambda x:(x*x-1)**2
    assert 4*0*(0*0-1)==0 and f(0)>f(1)
    # Unique feasible x=0 under x^2<=0, but 1+lambda*2x cannot vanish.
    assert all(x*x>0 for x in (-1,1))
    assert all(1+nu*2*0==1 for nu in range(5))
    print("PASS nonconvex stationarity and degenerate necessity counterexamples")


if __name__=="__main__":
    main()

