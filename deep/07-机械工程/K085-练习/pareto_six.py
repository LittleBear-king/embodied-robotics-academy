"""Six synthetic concept cards; no real design, shopping, validation or release."""
from dataclasses import dataclass
from fractions import Fraction as Q
import sys
import unittest

@dataclass(frozen=True)
class Candidate:
    name:str
    mass:int
    cost:int
    clearance:int | None

CASES=(Candidate("A",3,7,1),Candidate("B",4,5,1),Candidate("C",5,1,2),
       Candidate("D",5,7,1),Candidate("E",2,1,-1),Candidate("F",1,3,None))

def dominates(a,b):
    return a.mass<=b.mass and a.cost<=b.cost and (a.mass<b.mass or a.cost<b.cost)

def review(rows=CASES):
    if len({r.name for r in rows})!=len(rows): raise ValueError("unique toy labels")
    eligible=[r for r in rows if r.clearance is not None and r.clearance>=0]
    front=sorted(r.name for r in eligible if not any(dominates(q,r) for q in eligible))
    return {"front":front,
            "dominated":{r.name:sorted(q.name for q in eligible if dominates(q,r))
                         for r in eligible if r.name not in front},
            "conflict":sorted(r.name for r in rows if r.clearance is not None and r.clearance<0),
            "unknown":sorted(r.name for r in rows if r.clearance is None),
            "physical_authorization":False}

def score(c,w):
    if not 0<=w<=1: raise ValueError("weights outside declared range")
    return w*c.mass+(1-w)*c.cost

class Tests(unittest.TestCase):
    def test_independent_expected_partition(self):
        self.assertEqual(review(),{"front":["A","B","C"],"dominated":{"D":["A","B","C"]},
                                   "conflict":["E"],"unknown":["F"],"physical_authorization":False})
    def test_dominance_strict_at_least_one_dimension(self):
        self.assertFalse(dominates(CASES[0],Candidate("G",3,7,1)))
        self.assertTrue(dominates(CASES[0],CASES[3]))
    def test_b_is_not_a_weighted_minimizer(self):
        a,b,c=CASES[:3]
        for i in range(301):
            w=Q(i,300)
            self.assertGreater(score(b,w),min(score(a,w),score(c,w)))
    def test_forced_weight_before_filter_would_choose_failure(self):
        self.assertLess(score(CASES[4],Q(1,2)),min(score(x,Q(1,2)) for x in CASES[:4]))
    def test_bounds_order_and_closed_constraint(self):
        self.assertEqual(review(tuple(reversed(CASES))),review())
        self.assertIn("G",review(CASES+(Candidate("G",3,7,0),))["front"])
        with self.assertRaises(ValueError): review((*CASES,CASES[0]))

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        print(review())
        print("No simulated motion, real cost, manufacture, purchase or use.")
    else: sys.exit("use --test or no argument")
