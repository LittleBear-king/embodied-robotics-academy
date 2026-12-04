"""Synthetic series observer and ohmic load. No instrument access."""
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import product
import unittest

@dataclass(frozen=True)
class Range:
    name:str
    burden:tuple
    limit_ma:int

def audit(source_mv, source_ohm, load_ohm, threshold_mv, observer):
    def box(x):
        return (type(x) is tuple and len(x)==2 and
                all(type(t) is int and t>=0 for t in x) and x[0]<=x[1])
    if (not all(map(box,(source_mv,source_ohm,load_ohm,observer.burden))) or
        load_ohm[0]==0 or not observer.name or
        any(type(x) is not int or x<=0 for x in (threshold_mv,observer.limit_ma))):
        raise ValueError("invalid model")
    no=[]; yes=[]; current=[]; drop=[]
    for v,s,l,r in product(source_mv,source_ohm,load_ohm,observer.burden):
        i0=F(v,s+l); i1=F(v,s+l+r)
        no.append(i0*l); yes.append(i1*l); current.append(i1); drop.append(i1*r)
    def bound(x):return min(x),max(x)
    def qualify(x):
        return "PASS" if min(x)>=threshold_mv else "FAIL" if max(x)<threshold_mv else "OPEN"
    current_status=("WITHIN" if max(current)<=observer.limit_ma else
                    "OVER" if min(current)>observer.limit_ma else "OPEN")
    return (qualify(no),qualify(yes),current_status),tuple(map(bound,(no,yes,current,drop)))

class Cases(unittest.TestCase):
    def test_cause_with_same_source_and_load(self):
        a=Range("paper-A",(1,1),1000)
        self.assertEqual(audit((5000,5000),(1,1),(9,9),4200,a),
          (("PASS","FAIL","WITHIN"),((4500,4500),(F(45000,11),F(45000,11)),
                                    (F(5000,11),F(5000,11)),(F(5000,11),F(5000,11)))))
    def test_equal_and_range(self):
        a=Range("ideal",(0,0),500)
        self.assertEqual(audit((5000,5000),(1,1),(9,9),4500,a)[0],
                         ("PASS","PASS","WITHIN"))
        self.assertEqual(audit((5000,5000),(1,1),(9,9),4501,a)[0][:2],("FAIL","FAIL"))
        self.assertEqual(audit((5000,5000),(1,1),(9,9),4500,Range("x",(0,1),450))[0],
                         ("PASS","OPEN","OVER"))
        self.assertEqual(audit((5000,5000),(1,1),(9,9),4500,Range("x",(0,1),455))[0],
                         ("PASS","OPEN","OPEN"))
    def test_bad(self):
        for a in (Range("x",(0,-1),500),Range("x",(1,1),True)):
            with self.assertRaises(ValueError): audit((5000,5000),(1,1),(9,9),4500,a)
if __name__=="__main__":
    unittest.main()
