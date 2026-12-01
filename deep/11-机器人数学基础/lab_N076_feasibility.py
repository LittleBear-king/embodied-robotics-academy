from fractions import Fraction as Q
from itertools import product


def violation(x, y):
    return (max(0, -x), max(0,-y), max(0,x-4), max(0,3-y), max(0,x+y-8))


def base(x, y):
    return (x-6)**2+(y-2)**2


def candidates():
    return list(product(range(9),repeat=2))


def choose(points, key=base, accept=lambda x,y: not any(violation(x,y))):
    options = [(key(x,y),x,y) for x,y in points if accept(x,y)]
    return min(options) if options else None


def main():
    grid = candidates()
    assert choose(grid) == (5,4,3)
    # Independent continuous certificate: x <= 4 and y >= 3 imply
    # squared distances at least 4 and 1 respectively.
    assert (6-4)**2 + (3-2)**2 == 5
    assert not any(violation(4,3))
    print("PASS integer optimum matches independently certified continuous bound")
    penalized = min((base(x,y)+2*sum(violation(x,y)),x,y) for x,y in grid)
    assert penalized == (4,5,3) and any(violation(*penalized[1:]))
    print("PASS finite soft penalty selects infeasible candidate")
    for scale in (1,7):
        winner = choose(grid,key=lambda x,y:scale*base(x,y)+11)
        assert winner is not None and winner[1:]==(4,3)
    assert choose(grid,accept=lambda x,y:not any(violation(x,y)) and x>=5) is None
    print("PASS objective monotone scaling and empty feasible set have different semantics")
    assert not any(violation(Q(4),Q(3)))
    assert any(violation(Q(4_001,1_000),Q(3)))
    assert any(violation(Q(4),Q(2_999,1_000)))
    assert violation(Q(4),Q(4_001,1_000))==(0,0,0,0,Q(1,1000))
    print("PASS independently constructed one-sided boundary cases")
    ends = [(0,3),(4,3)]
    center = Q(2),Q(3)
    def separated(x,y):
        return not any(violation(x,y)) and (x<=1 or x>=3)
    assert all(separated(*p) for p in ends)
    assert not separated(*center) and not any(violation(*center))
    print("PASS nonconvex disconnected feasible set is not safe under interpolation")
    # A componentwise post-clamp need not enforce a coupled constraint.
    assert (min(7,4),max(7,3))==(4,7)
    assert violation(4,7)==(0,0,0,0,3)
    assert choose([(4,5),(3,5),(2,6)],key=lambda x,y:0)==(0,2,6)
    print("PASS coupled feasibility and deterministic tie handling remain separate")


if __name__=="__main__":
    main()

