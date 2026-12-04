"""Exact abstract 2D range geometry only; no planning or actuation interface."""
from dataclasses import dataclass, replace
from fractions import Fraction as F
from itertools import product
import sys
import unittest

VERSION="paper-rb009-v1"
BLOCK=((-1,1),(-1,1))

@dataclass(frozen=True)
class Path:
    a: tuple
    b: tuple
    version: str=VERSION
    units: str="grid"
    model: str="straight"

def pair(p):
    return type(p) is tuple and len(p)==2 and all(type(x) is int for x in p)

def in_outer(p):
    x,y=p
    return abs(x)<=4 and abs(y)<=4 and abs(x)+abs(y)<=5

def blocked(p):
    return all(lo<=v<=hi for v,(lo,hi) in zip(p,BLOCK))

def window(a,b):
    lo,hi=F(0),F(1)
    for start,end,(low,high) in zip(a,b,BLOCK):
        step=end-start
        if step==0:
            if not low<=start<=high:
                return None
            continue
        u,v=sorted((F(low-start,step),F(high-start,step)))
        lo,hi=max(lo,u),min(hi,v)
        if lo>hi:
            return None
    return lo,hi

def check(p):
    if p.version!=VERSION or p.units!="grid" or p.model not in ("straight","samples"):
        raise ValueError("contract")
    if not pair(p.a) or not pair(p.b):
        raise ValueError("shape")
    if not (in_outer(p.a) and in_outer(p.b)):
        return "OUTER",None
    if blocked(p.a) or blocked(p.b):
        return "BLOCKED_ENDPOINT",None
    if p.model=="samples":
        return "UNKNOWN_BETWEEN",None
    hit=window(p.a,p.b)
    return ("BLOCKED_PATH",hit) if hit is not None else ("WITHIN_MODEL",None)

SAFE=Path((-3,2),(3,2))
STACK={"clear":SAFE, "middle":Path((-3,0),(3,0)),
       "boundary":Path((-3,1),(3,1)), "corner_touch":Path((-2,0),(0,2)),
       "coupling":Path((4,2),(3,2)), "blocked_endpoint":Path((0,0),(3,2)),
       "samples":replace(SAFE,model="samples")}

class Cases(unittest.TestCase):
    def test_seven_labels(self):
        self.assertEqual([check(p)[0] for p in STACK.values()],
                         ["WITHIN_MODEL","BLOCKED_PATH","BLOCKED_PATH","BLOCKED_PATH",
                          "OUTER","BLOCKED_ENDPOINT","UNKNOWN_BETWEEN"])

    def test_precise_hit_and_touch(self):
        self.assertEqual(check(STACK["middle"])[1],(F(1,3),F(2,3)))
        self.assertEqual(check(STACK["boundary"])[1],(F(1,3),F(2,3)))
        self.assertEqual(check(STACK["corner_touch"])[1],(F(1,2),F(1,2)))

    def test_axis_bounds_not_enough(self):
        self.assertTrue(all(abs(x)<=4 for x in STACK["coupling"].a))
        self.assertFalse(in_outer(STACK["coupling"].a))
        self.assertTrue(in_outer((4,1)))

    def test_dense_exact_oracle(self):
        pts=list(product(range(-2,3),repeat=2))
        for a,b in product(pts,repeat=2):
            w=window(a,b)
            for k in range(9):
                t=F(k,8)
                p=tuple(x+(y-x)*t for x,y in zip(a,b))
                self.assertEqual(w is not None and w[0]<=t<=w[1],blocked(p))

    def test_no_inference_from_endpoints(self):
        a,b=SAFE.a,SAFE.b
        self.assertEqual(check(Path(a,b,"paper-rb009-v1","grid","samples"))[0],"UNKNOWN_BETWEEN")
        self.assertEqual(check(Path(a,(0,0)))[0],"BLOCKED_ENDPOINT")
        self.assertEqual(check(Path((0,0),b))[0],"BLOCKED_ENDPOINT")

    def test_contract(self):
        for p in (replace(SAFE,units="mm"),replace(SAFE,version="g2"),
                  replace(SAFE,model="arc"),replace(SAFE,a=(True,2))):
            with self.assertRaises(ValueError):
                check(p)

if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(VERSION,"abstract grid; t is normalized path progress")
        for label,p in STACK.items():
            print(label,p.a,p.b,p.model,check(p))
    else:
        unittest.main()
