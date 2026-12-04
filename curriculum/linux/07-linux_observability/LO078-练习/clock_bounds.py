"""Pure synthetic affine-clock interval arithmetic."""
import argparse
from fractions import Fraction
from itertools import combinations_with_replacement, product


def require(ok):
    if not ok:
        raise RuntimeError("synthetic check failed")


def scale(bounds,w):
    return min(w*x for x in bounds),max(w*x for x in bounds)


def mapped(x, x1, a, b):
    t=Fraction(x,x1)
    p=scale(a,1-t)
    q=scale(b,t)
    return p[0]+q[0],p[1]+q[1]


def span(lo,hi,x1,a,b):
    slope=(Fraction(b[0]-a[1],x1),Fraction(b[1]-a[0],x1))
    return scale(slope,hi-lo)


def run():
    a,b=(100,102),(112,114)
    require(mapped(5,10,a,b)==(106,108))
    require(mapped(20,10,a,b)==(122,128))
    require(span(3,7,10,a,b)==(4,Fraction(28,5)))
    u,v=mapped(3,10,a,b),mapped(7,10,a,b)
    require((v[0]-u[1],v[1]-u[0])==(Fraction(14,5),Fraction(34,5)))
    require((107-108,109-106)==(-1,3))
    tested=0
    for a0,a1,b0,b1 in combinations_with_replacement(range(6),4):
        for x in range(-2,5):
            possible={Fraction(y)+Fraction((z-y)*x,2)
                      for y,z in product(range(a0,a1+1),range(b0,b1+1))}
            require(mapped(x,2,(a0,a1),(b0,b1))==(min(possible),max(possible)))
            tested+=1
    require(tested==882)
    return "LO078 offline: midpoint=[106,108] extrapolation=[122,128]; joint duration=[4,28/5] independent outer=[14/5,34/5]; difference=[-1,3]; grid=882"


if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--report",action="store_true",required=True)
    p.parse_args()
    print(run())
