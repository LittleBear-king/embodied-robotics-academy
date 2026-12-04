from dataclasses import dataclass, replace
from fractions import Fraction as F
from itertools import product
import unittest
import sys

@dataclass(frozen=True)
class Spec:
    width: int = 10
    height: int = 4
    span: int = 10
    slab: tuple = (4,6,3)
    clearance: int = 0
    version: str = "swing-paper-v1"
    units: tuple = ("mm","ms")
    axis: str = "paper-ground-xz"
    source: str = "paper-trajectory"
    epoch: int = 1

def point(s,u):
    return s.width*u,4*s.height*u*(1-u)

def derivative(s,u):
    return F(s.width,s.span),F(4*s.height,s.span)*(1-2*u)

def evaluate(s):
    if (s.version!="swing-paper-v1" or s.units!=("mm","ms")
            or s.axis!="paper-ground-xz" or s.source!="paper-trajectory"
            or type(s.epoch) is not int or s.epoch!=1
            or any(type(v) is not int for v in (s.width,s.height,s.span,s.clearance))
            or s.width<=0 or s.height<0 or s.span<=0 or s.clearance<0
            or type(s.slab) is not tuple or len(s.slab)!=3
            or any(type(v) is not int for v in s.slab)
            or not (0<=s.slab[0]<=s.slab[1]<=s.width) or s.slab[2]<0):
        return "INVALID",None,None
    a,b,h=s.slab
    boundary=tuple((F(p,s.width),point(s,F(p,s.width))[1]-h-s.clearance)
                   for p in (a,b))
    u,gap=min(boundary,key=lambda x:x[1])
    return ("VIOLATION" if gap<0 else "BOUNDARY" if gap==0 else "CLEAR"),u,gap

def sparse(s,samples):
    a,b,h=s.slab
    tested=[z-h-s.clearance for x,z in (point(s,u) for u in samples) if a<=x<=b]
    return ("NOT_SAMPLED" if not tested else "SAMPLE_VIOLATION" if min(tested)<0
            else "SAMPLE_NONNEGATIVE")

class Checks(unittest.TestCase):
    def test_equal_endpoints(self):
        a,b=Spec(),Spec(height=2)
        self.assertEqual([point(a,u) for u in (F(0),F(1))],
                         [point(b,u) for u in (F(0),F(1))])
        self.assertEqual(evaluate(a),("CLEAR",F(2,5),F(21,25)))
        self.assertEqual(evaluate(b)[0],"VIOLATION")

    def test_sparse(self):
        a=Spec(slab=(4,6,4))
        self.assertEqual(sparse(a,(F(0),F(1,2),F(1))),"SAMPLE_NONNEGATIVE")
        self.assertEqual(evaluate(a),("VIOLATION",F(2,5),F(-4,25)))
        self.assertEqual(sparse(replace(a,slab=(1,2,4)),(F(0),F(1,2),F(1))),
                         "NOT_SAMPLED")

    def test_boundaries(self):
        self.assertEqual(evaluate(Spec(slab=(5,5,4))),("BOUNDARY",F(1,2),0))
        self.assertEqual(evaluate(Spec(slab=(0,10,0))),("BOUNDARY",F(0),0))
        self.assertEqual(evaluate(Spec(slab=(4,6,3),clearance=1))[0],"VIOLATION")

    def test_derivatives(self):
        self.assertEqual(derivative(Spec(),F(0)),(1,F(8,5)))
        self.assertEqual(derivative(Spec(),F(1)),(1,F(-8,5)))
        self.assertEqual(derivative(Spec(span=20),F(1)),(F(1,2),F(-4,5)))
        self.assertEqual(evaluate(Spec()),evaluate(Spec(span=20)))

    def test_identity(self):
        for kw in (dict(axis="other"),dict(source="echo"),dict(epoch=0),
                   dict(width=0),dict(span=0),dict(units=("m","s")),dict(height=True),
                   dict(version="old"),dict(slab=(6,4,3)),dict(clearance=-1)):
            self.assertEqual(evaluate(replace(Spec(),**kw))[0],"INVALID")

    def test_grid(self):
        count=0
        for ht,a,b,h in product(range(5),range(11),range(11),range(5)):
            if a>b:
                continue
            s=Spec(height=ht,slab=(a,b,h))
            vals=[]
            for q in range(21):
                x=F(a)+F(b-a,20)*q
                z=F(ht,25)*x*(10-x)
                vals.append(z-h)
            self.assertEqual(evaluate(s)[2],min(vals))
            count+=1
        self.assertEqual(count,1650)

def report():
    print("swing-paper-v1; mm/ms; paper-ground-xz; epoch=1; physical=UNVERIFIED")
    for name,s in (
        ("high",Spec()),("same-endpoints-low",Spec(height=2)),
        ("sample-hidden",Spec(slab=(4,6,4))),("exact-contact",Spec(slab=(5,5,4))),
        ("with-extra-clearance",Spec(clearance=1)),("slower",Spec(span=20)),
    ):
        print(name,evaluate(s),sparse(s,(F(0),F(1,2),F(1))),
              derivative(s,F(0)),derivative(s,F(1)))
    print("grid=1650; min-gap from slab interval endpoints; no whole-leg sweep")

if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        report()
    else:
        unittest.main()
