from dataclasses import dataclass,replace
from fractions import Fraction as F
from itertools import product
import sys
import unittest

@dataclass(frozen=True)
class Case:
    slope: tuple | None = (3,4,5)
    weight: int = 20
    mu: F | None = F(3,4)
    extra: int = 0
    tick: int = 8
    axis: str = "paper-uphill"
    units: tuple = ("ratio","mN")
    version: str = "slope-paper-v1"
    epoch: int = 1
    source: str = "paper-plane"

def evaluate(x):
    if (x.axis!="paper-uphill" or x.units!=("ratio","mN")
            or x.version!="slope-paper-v1" or x.source!="paper-plane"
            or type(x.epoch) is not int or x.epoch!=1
            or type(x.tick) is not int or x.tick!=8
            or type(x.weight) is not int or x.weight<=0
            or type(x.extra) is not int
            or x.mu is not None and (type(x.mu) is not F or x.mu<0)):
        return "INVALID",None,None,None,None
    if x.slope is None:
        return "UNKNOWN_PLANE",None,None,None,None
    if (type(x.slope) is not tuple or len(x.slope)!=3
            or any(type(q) is not int for q in x.slope)):
        return "INVALID",None,None,None,None
    a,b,c=x.slope
    if b<=0 or c<=0 or a*a+b*b!=c*c:
        return "INVALID",None,None,None,None
    normal=F(x.weight*b,c)
    needed=F(x.weight*a,c)-x.extra
    if x.mu is None:
        return "UNKNOWN_FRICTION",normal,needed,None,None
    capacity=x.mu*normal
    margin=capacity-abs(needed)
    return ("STATIC_CANDIDATE" if margin>0 else "STATIC_EDGE" if margin==0
            else "STATIC_INFEASIBLE"),normal,needed,capacity,margin

class Checks(unittest.TestCase):
    def test_slope_and_boundary(self):
        self.assertEqual(evaluate(Case()),("STATIC_EDGE",16,12,12,0))
        self.assertEqual(evaluate(Case(mu=F(1,2))),
                         ("STATIC_INFEASIBLE",16,12,8,-4))
        self.assertEqual(evaluate(Case(mu=F(1))),
                         ("STATIC_CANDIDATE",16,12,16,4))

    def test_sign_and_flat(self):
        self.assertEqual(evaluate(Case(slope=(-3,4,5))),("STATIC_EDGE",16,-12,12,0))
        self.assertEqual(evaluate(Case(slope=(0,1,1))),("STATIC_CANDIDATE",20,0,15,15))
        self.assertEqual(evaluate(Case(extra=14))[1:],(16,-2,12,10))
        self.assertEqual(evaluate(Case(slope=(0,1,1),mu=F(0))),
                         ("STATIC_EDGE",20,0,0,0))

    def test_unknown_is_not_flat(self):
        self.assertEqual(evaluate(Case(slope=None)),("UNKNOWN_PLANE",None,None,None,None))
        self.assertEqual(evaluate(Case(mu=None)),("UNKNOWN_FRICTION",16,12,None,None))
        self.assertEqual(evaluate(Case(mu=F(0)))[0],"STATIC_INFEASIBLE")

    def test_negative_contract(self):
        for kw in (dict(axis="world"),dict(source="echo"),dict(weight=0),dict(epoch=2),
                   dict(tick=9),dict(mu=F(-1)),dict(extra=True),dict(units=("deg","mN")),
                   dict(slope=(3,4,6)),dict(slope=(5,0,5)),dict(slope=(3,-4,5))):
            self.assertEqual(evaluate(replace(Case(),**kw))[0],"INVALID")

    def test_scale(self):
        self.assertEqual(evaluate(Case(slope=(6,8,10))),evaluate(Case()))
        x=evaluate(Case(weight=40))
        self.assertEqual(x,("STATIC_EDGE",32,24,24,0))

    def test_grid(self):
        n=0
        for a,b,c in ((0,1,1),(3,4,5),(-3,4,5),(5,12,13),(-5,12,13)):
            for w,ext,num in product(range(1,9),range(-4,5),range(7)):
                got=evaluate(Case(slope=(a,b,c),weight=w,extra=ext,mu=F(num,4)))
                s= num*w*b-4*abs(w*a-ext*c)
                self.assertEqual(got[0],"STATIC_EDGE" if s==0 else
                                 "STATIC_CANDIDATE" if s>0 else "STATIC_INFEASIBLE")
                self.assertEqual(got[-1]*4*c,s)
                n+=1
        self.assertEqual(n,2520)

def report():
    print("slope-paper-v1; trigonometric ratios, mN; physical=UNVERIFIED")
    for name,x in (
        ("baseline",Case()),("same-plane-less-friction",Case(mu=F(1,2))),
        ("reverse",Case(slope=(-3,4,5))),("flat",Case(slope=(0,1,1))),
        ("overcompensated",Case(extra=14)),("unknown-plane",Case(slope=None)),
        ("unknown-friction",Case(mu=None)),
    ):
        print(name,*(evaluate(x)))
    print("grid=2520; columns=status,normal,required-signed,capacity,reserve")

if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        report()
    else:
        unittest.main()
