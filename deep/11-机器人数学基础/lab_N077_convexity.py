from fractions import Fraction as Q
from itertools import product
from pathlib import Path
from xml.etree import ElementTree as ET


def f(p):
    x,y = p
    return x*x+x*y+y*y


def blend(a,b,t):
    return tuple((1-t)*x+t*y for x,y in zip(a,b))


def grad(p):
    x,y = p
    return (2*x+y,x+2*y)


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def main():
    pts = list(product([Q(i,2) for i in range(-4,5)], repeat=2))
    assert min((f(p),p) for p in pts)==(0,(0,0))
    for x,y in pts:
        assert f((x,y)) == Q(3,4)*(x+y)**2+Q(1,4)*(x-y)**2
        assert f((x,y)) >= (x*x+y*y)/2
    print("PASS independent completing of squares and unique unconstrained optimum")
    for a,b in product(pts,repeat=2):
        d = tuple(y-x for x,y in zip(a,b))
        assert f(b)-f(a)-dot(grad(a),d)==f(d)>=dot(d,d)/2
        t = Q(1,3)
        assert (1-t)*f(a)+t*f(b)-f(blend(a,b,t))==t*(1-t)*f(d)
    print("PASS supporting plane and Jensen gap exact identities")
    assert f((1,-1))==1 and f((1,1))==3
    assert (f((1,-1))*2)/dot((1,-1),(1,-1))==1
    print("PASS strong convexity modulus 1 is sharp along weakest eigenvector")
    branch = [(f(p), p) for p in pts if p[0]>=1]
    assert min(branch)==(Q(3,4),(1,Q(-1,2)))
    assert grad((1,Q(-1,2)))==(Q(3,2),0)
    print("PASS boundary minimizer with nonzero gradient and nonnegative support slope")
    admissible = lambda p: max(map(abs,p))>=1
    ring = [(f(p),p) for p in pts if admissible(p)]
    optimum = min(v for v,p in ring)
    modes = {p for v,p in ring if v==optimum}
    assert optimum==Q(3,4) and modes=={(1,Q(-1,2)),(-1,Q(1,2)),(Q(1,2),-1),(Q(-1,2),1)}
    assert admissible((1,0)) and admissible((-1,0))
    assert not admissible(blend((-1,0),(1,0),Q(1,2)))
    print("PASS square obstacle breaks convexity and convex cost has four global minimizers")
    well = lambda x: (x*x-1)**2
    assert well(0)>Q(1,2)*(well(-1)+well(1))
    svg = Path(__file__).with_name("N077-obstacle.svg")
    root = ET.parse(svg).getroot()
    labelled = {item.attrib.get("id") for item in root.iter()}
    assert root.tag.endswith("svg") and {"obstacle","endpoint-left","endpoint-right","bad-midpoint"}<=labelled
    print("PASS nonconvex objective counterexample and labelled local obstacle figure")


if __name__ == "__main__":
    main()

