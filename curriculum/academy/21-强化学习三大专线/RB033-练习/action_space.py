from dataclasses import dataclass,replace
from itertools import product
from fractions import Fraction as F
import sys
import unittest

@dataclass(frozen=True)
class Proposal:
    values:tuple
    names:tuple=("lift","lean")
    units:tuple=("normalized","normalized")
    interpretation:str="absolute-paper-offset"
    version:str="action-paper-v1"
    epoch:int=2
    frame:str="paper-canonical"
    produced:int=9
    source:str="paper-proposal"

def choose(p,now=10):
    if (p.version!="action-paper-v1" or type(p.epoch) is not int or p.epoch!=2
            or p.names!=("lift","lean") or p.units!=("normalized","normalized")
            or p.interpretation!="absolute-paper-offset" or p.frame!="paper-canonical"
            or p.source!="paper-proposal" or type(p.produced) is not int
            or type(now) is not int or not 0<=p.produced<=now
            or type(p.values) is not tuple or len(p.values)!=2
            or any(type(v) not in (int,F) for v in p.values)):
        return "INVALID",None,None
    if now-p.produced>2:
        return "STALE",None,None
    a,b=p.values
    if not (-1<=a<=1 and -1<=b<=1):
        return "OUTSIDE_BOX",None,None
    # Virtual output offsets: both mrad, neutral offsets +2 and -1.
    physical=(2+4*a,-1+2*b)
    if abs(physical[0]-2)+abs(physical[1]+1)>4:
        return "COUPLING_DENIED",physical,None
    return "ADOPTED_ON_PAPER",physical,physical

class Checks(unittest.TestCase):
    def test_bounds(self):
        self.assertEqual(choose(Proposal((0,0))),("ADOPTED_ON_PAPER",(2,-1),(2,-1)))
        self.assertEqual(choose(Proposal((1,0))),("ADOPTED_ON_PAPER",(6,-1),(6,-1)))
        self.assertEqual(choose(Proposal((-1,0))),("ADOPTED_ON_PAPER",(-2,-1),(-2,-1)))
        self.assertEqual(choose(Proposal((F(5,4),0)))[0],"OUTSIDE_BOX")

    def test_coupling(self):
        self.assertEqual(choose(Proposal((1,1))),("COUPLING_DENIED",(6,1),None))
        self.assertEqual(choose(Proposal((F(1,2),1)))[0],"ADOPTED_ON_PAPER")
        self.assertEqual(choose(Proposal((1,F(1,2))))[0],"COUPLING_DENIED")
        self.assertEqual(choose(Proposal((-1,-1)))[0],"COUPLING_DENIED")

    def test_identity(self):
        p=Proposal((0,0))
        for kw in (dict(version="old"),dict(epoch=1),dict(frame="other"),dict(source="echo"),
                   dict(names=("lean","lift")),dict(units=("mrad","mrad")),
                   dict(interpretation="increment"),dict(values=(True,0)),
                   dict(values=(0,)),dict(produced=11)):
            self.assertEqual(choose(replace(p,**kw))[0],"INVALID")

    def test_time(self):
        p=Proposal((0,0))
        self.assertEqual(choose(replace(p,produced=8))[0],"ADOPTED_ON_PAPER")
        self.assertEqual(choose(replace(p,produced=7))[0],"STALE")
        self.assertEqual(choose(p,now=8)[0],"INVALID")

    def test_absolute_not_accumulated(self):
        p=Proposal((F(1,2),0))
        self.assertEqual([choose(p,t)[2] for t in (9,10,11)],[(4,-1)]*3)
        self.assertIsNone(choose(p,12)[2])

    def test_grid(self):
        count=0
        for i,j in product(range(-9,10),repeat=2):
            p=Proposal((F(i,8),F(j,8)))
            got=choose(p)
            if max(abs(i),abs(j))>8:
                self.assertEqual(got,("OUTSIDE_BOX",None,None))
            else:
                legal=abs(2*i)+abs(j)<=16
                self.assertEqual(got[0],"ADOPTED_ON_PAPER" if legal else "COUPLING_DENIED")
                self.assertEqual((2*(got[1][0]-2),4*(got[1][1]+1)),(i,j))
                self.assertEqual(got[2],got[1] if legal else None)
            count+=1
        self.assertEqual(count,361)

def report():
    print("action-paper-v1; order=lift,lean; output=mrad; physical=UNVERIFIED")
    for label,p in (
        ("neutral",Proposal((0,0))),("single-edge",Proposal((1,0))),
        ("box-valid-coupling-bad",Proposal((1,1))),
        ("half-first",Proposal((F(1,2),1))),("half-second",Proposal((1,F(1,2)))),
        ("outside",Proposal((F(5,4),0))),("wrong-mode",Proposal((0,0),interpretation="increment")),
        ("stale",Proposal((0,0),produced=7)),
    ):
        print(label,p.values,*choose(p))
    print("grid=361; columns=status,decoded,adopted; no actuation")

if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        report()
    else:
        unittest.main()
