from fractions import Fraction as Q


def cost(x,y):
    p,q=x-2,y-1
    return 2*p*p+2*p*q+Q(3,2)*q*q


def grad(x,y):
    return 4*(x-2)+2*(y-1),2*(x-2)+3*(y-1)


def equality(bound):
    bound=Q(bound)
    y=1-Q(2,3)*(bound-2)
    gx,gy=grad(bound,y)
    assert gy==0
    return (bound,y),-gx


def solve(bound):
    bound=Q(bound)
    if bound>=2:
        return (Q(2),Q(1)),Q(0)
    return equality(bound)


def main():
    assert 4*3-2**2==8
    for j in range(-5,6):
        for k in range(-5,6):
            x,y=Q(j,3),Q(k,3)
            p,q=x-2,y-1
            assert cost(x,y)==Q(4,3)*p*p+Q(3,2)*(q+Q(2,3)*p)**2
    print("PASS positive curvature and independent square completion")
    x,lam=solve(1)
    assert x==(1,Q(5,3)) and lam==Q(8,3)
    assert grad(*x)==(-lam,0) and cost(*x)==Q(4,3)
    assert cost(1,1)==2>cost(*x)
    print("PASS paper two-variable constrained optimum and naive clamp negative control")
    u=(Q(0),Q(1))
    dx,dy=2,0
    alpha=(1-u[0])/dx
    edge=(u[0]+alpha*dx,u[1]+alpha*dy)
    assert alpha==Q(1,2) and edge==(1,1)
    assert grad(*edge)[1]==-2
    assert (edge[0],edge[1]-grad(*edge)[1]/3)==x
    print("PASS blocking step and feasible tangent refinement")
    assert equality(3)==((3,Q(1,3)),Q(-8,3))
    assert solve(3)==((2,1),0)
    assert solve(2)==((2,1),0) and equality(2)[1]==0
    print("PASS wrong active-set multiplier releases clamp; weak activity uses zero multiplier")
    for b in (-2,0,1,2,3):
        p,lam=solve(b)
        assert p[0]<=b and lam>=0 and lam*(p[0]-b)==0
        assert grad(*p)==(-lam,0)
    eps=Q(1,1000)
    assert (cost(*solve(1+eps)[0])-cost(*solve(1)[0]))/eps == -Q(8,3)+Q(4,3)*eps
    print("PASS exact parametric KKT and sensitivity at fixed active set")
    singular=lambda x,y:(x-2)**2
    assert singular(1,-10)==singular(1,0)==singular(1,10)==1
    assert cost(1,-10)>cost(*x) and cost(1,10)>cost(*x)
    print("PASS positive semidefinite alternative can have nonunique boundary minimizers")


if __name__=="__main__":
    main()

